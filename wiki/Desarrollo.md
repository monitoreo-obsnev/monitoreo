*[English version](Development)*

# Desarrollo

Para quien cambia el código de MonitorEO o publica sus versiones. Para usar las herramientas, empieza por
[Inicio](Home#por-dónde-empiezo).

## Cómo se hace un cambio

Tres personas cambian MonitorEO a la vez, y cada función llega a todas las herramientas. Por eso todos los cambios
siguen el mismo camino:

1. **Una rama por cambio**, desde `origin/main` al día (`git fetch origin` y `git switch -c <tema> origin/main`).
   Nunca se hacen commits en `main`.
2. **Mira qué hacen los demás y anuncia tu cambio** (decisión del equipo de 2026-11-27). Las ramas se quedan en cada
   ordenador hasta su pull request, así que el trabajo en curso solo se ve en los issues con la etiqueta
   `in progress` y en los pull requests abiertos (`gh issue list --label "in progress"`, `gh pr list --state open`).
   Si alguno toca los mismos ficheros o la misma función, ponte de acuerdo con su autor antes de empezar. Cuando sepas
   lo que tocará tu cambio, abre un issue con la etiqueta `in progress`, asignado a ti, con lo que hará y lo que
   tocará; su pull request lo cierra (`Closes #<n>`). Una versión (su rama `release-*` es el aviso) y la documentación
   sola no lo necesitan.
3. **El cambio en todas las herramientas que tienen esa función**, con su ayuda:
   - una variable nueva va con sus referencias con DOI (de la fórmula y de los datos de Earth Engine, con su línea de
     créditos), con su unidad en UDUNITS y en la ayuda del servidor MCP, del asistente, de QGIS y de R;
   - una opción nueva llega a la línea de comandos, al servidor MCP, al asistente, a QGIS, a R, a la app de Earth
     Engine, a la app de campo y al visor, o se explica en el pull request por qué no.
4. **Pruebas** que cubren el cambio, y las pruebas sin conexión pasan (ver [Pruebas](#pruebas)). Si cambió el
   roxygen de R, la ayuda se regenera con roxygen2. Si cambió el catálogo, la app de Earth Engine se rehace con
   `gee/build.py`; la prueba `test_app_has_the_catalog` avisa si no.
5. **La wiki**, en las páginas en español y en inglés de la carpeta `wiki/` del repositorio, en la misma rama y el
   mismo pull request que el código. Si cambian sus secciones o sus páginas, la barra lateral (con todas las
   secciones) se rehace con `python wiki/scripts/sidebar.py`; la prueba `tests/test_wiki_folder.py` avisa si no.
6. **El registro de cambios** (*changelog*), al final del `README.md`: lo que notan los usuarios va, en inglés, bajo
   `### Unreleased`, una línea por cambio con las herramientas a las que llega:
   `- **QGIS plugin, Earth Engine app**: <lo que reciben los usuarios>.`, o
   `- **Assistant** (fix): <el error que ya no ocurre>.` para un error corregido. La versión siguiente le pone su
   título. `.github/changelog.py` tiene el formato y los nombres de las herramientas; `tests/test_changelog.py` lo
   comprueba.
7. Justo antes del pull request, **`main` se fusiona en la rama** (`git merge origin/main`, sin rebase) y se pasan las
   pruebas otra vez: un merge sin conflictos de texto puede romper lo que `main` añadió entretanto.
8. **Un pull request a `main`**, con la lista de la plantilla (`.github/PULL_REQUEST_TEMPLATE.md`) y lo que no se ha
   comprobado. En cada pull request GitHub pasa las pruebas sin conexión y el comprobador de la rama (el flujo
   **Tests**, `.github/workflows/tests.yml`) sobre la fusión de la rama con `main`, en un entorno limpio; un pull
   request solo se fusiona con ese flujo en verde (la protección de `main` puede exigirlo). Lo fusiona quien lo abrió
   cuando está listo y en verde
   (`gh pr checks <n> --watch` y luego `gh pr merge <n> --merge --delete-branch`); a `main` no se sube nada
   directamente. Al fusionarlo, el flujo **Wiki** (`.github/workflows/wiki.yml`) copia `wiki/` en el `master` de la
   wiki y la publica: nadie sube la wiki a mano ni la edita en el editor web de GitHub, que la siguiente ejecución
   sobrescribe (decisión del equipo de 2026-12-21).
9. **Las ramas fusionadas se borran siempre.** El flujo `.github/workflows/delete-merged-branch.yml` borra la rama
   de GitHub al fusionar su pull request. En local se borran con `git branch -d <rama>` (no borra una rama sin
   fusionar). Con `git config fetch.prune true`, `git fetch` olvida las ramas borradas en
   GitHub.

**Con Claude Code**, el repositorio trae esta metodología como un *skill*, `monitoreo-change`
(`.claude/skills/monitoreo-change`), que Claude sigue en cada cambio sin que haya que pedírselo, y un `CLAUDE.md`
que se lo recuerda. Tiene guías para cada tipo de cambio (`references/`: una variable nueva, una función u opción,
la documentación, una versión). También trae un comprobador de la rama, que se puede usar con o sin Claude:

```bash
python .claude/skills/monitoreo-change/scripts/check_change.py --tests
```

El comprobador mira:
- que se trabaja en una rama y que se fusiona con `origin/main` sin conflictos;
- que `main` no ha cambiado el skill ni `CLAUDE.md` desde que empezó la rama (Claude los lee de la rama, así que una
  rama atrasada seguiría las reglas antiguas hasta fusionar `main`);
- en una versión: que su etiqueta es nueva y posterior a la última, y que no hay otra versión en curso;
- las referencias, los datos y las unidades UDUNITS de cada variable;
- que la app de Earth Engine, la wiki (`wiki/`) y la ayuda de las herramientas conocen las variables nuevas;
- la ayuda de R, `.zenodo.json` y las versiones;
- el registro de cambios del README: su formato, su última versión frente a las de los ficheros y, si la rama cambia
  lo que reciben los usuarios, que tenga sus líneas.

Claude pide permiso antes de subir una rama, de abrir o fusionar un pull request, de actualizar la app de Earth Engine
en el Code Editor o de desplegar el intermediario de la cuenta compartida; el issue que anuncia un cambio lo abre sin
preguntar. Tras cada fusión que cambia lo que reciben los usuarios publica una versión, sin volver a preguntar
(decisión del equipo de 2026-11-09); la documentación que le pidas sin código va en un pull request que solo cambia
`wiki/`, que abre y fusiona cuando **Tests** está en verde, también sin volver a preguntar (2026-12-21).
Antes de calcular en Earth Engine, dice con qué proyecto lo hará. Para mejorar el skill, cámbialo en un pull request
como cualquier otro cambio; `evals/` tiene sus casos de prueba. Cada uno tiene su propio Claude, y la memoria de uno
no la ven los demás: las decisiones del equipo van al skill o a `CLAUDE.md`, en un pull request, nunca solo a la
memoria de un Claude.

## Idiomas de los textos

Los textos de las herramientas (plugin de QGIS, asistente de IA, app de Earth Engine, visor de resultados,
informes, instaladores, línea de comandos, paquetes de R y de Python, servidor MCP) están en inglés; la documentación,
en español e inglés. Cada página de la wiki tiene su página en inglés (y el README, los dos idiomas). Así, los textos
nuevos de una herramienta se escriben en inglés y las secciones nuevas del manual, en los dos idiomas. El asistente
de IA sigue respondiendo en el idioma de cada pregunta.

## Dónde está cada herramienta

Todas usan **las mismas funciones** (`monitoreo.services`), así que el mismo cálculo da el mismo resultado en todas;
la app de Earth Engine es la traducción a JavaScript del núcleo del paquete.

| Herramienta | Carpeta del [repositorio](https://github.com/monitoreo-obsnev/monitoreo) | Manual |
|---|---|---|
| App de Earth Engine | `gee` | [App de Earth Engine](App-de-Earth-Engine) |
| Paquete de Python `monitoreo` y línea de comandos | `src/monitoreo` (`cli.py`) | [Python](Python), [Línea de comandos](Línea-de-comandos) |
| Plugin de QGIS **MonitorEO** | `qgis/monitoreo_qgis` | [QGIS](QGIS) |
| Servidor MCP | `src/monitoreo/mcp_server.py` | [MCP](MCP) |
| Asistente de IA | `src/monitoreo/assistant.py` (servidor web, ventana y cliente del MCP), `ui/assistant.html` (la página, con Leaflet en `ui/vendor`), `report.py` (el informe y las vistas del mapa), `report_es.py` (sus textos en español), `engine.py` (Ollama) y `manual.py` (búsqueda en esta wiki); `wiki.py`, la sección de esta wiki de cada variable, para los enlaces de los resultados (`manual`; su copia en `gee/core.js`, `wikiSection`; `tests/test_wiki_links.py` comprueba que cada variable del catálogo tiene la suya y que sus títulos son los de Conceptos y Concepts) | [Asistente](Asistente) |
| Paquete de R `monitoreo` | `r/monitoreo` | [R](R) |
| Visor de resultados | `src/monitoreo/viewer`, `monitoreo publish` | [Visor de resultados](Visor-de-resultados) |
| App de campo **MonitorEO Campo** (Android e iPhone) | `campo` (ver [App de campo](#app-de-campo)) | [App de campo](App-de-campo) |

Todo se calcula en Google Earth Engine: con la cuenta y el proyecto de cada usuario o, sin proyecto, con la
[cuenta compartida](#cuenta-compartida) de MonitorEO (la app, siempre con el proyecto de MonitorEO). El único servidor
es el pequeño intermediario de la cuenta compartida, en Cloud Run.

## Catálogo

`src/monitoreo/catalog.json` es el catálogo de variables y se mantiene a mano en este repositorio: colección,
fórmula, escala y desplazamiento de las bandas, unidad, bandas de calidad y rampa de colores de cada una.
`catalog.EXTRA` añade el NBR, el RBR y el RdNBR de Sentinel-2 y Landsat (incendios; el RdNBR, también de MODIS Terra
y Aqua), las capas fijas (la elevación y la pendiente, con la plantilla `DEM`; las variables de WorldClim; el índice
topográfico de humedad, `TWI`, ref 148, con la plantilla `MERIT_HYDRO`) y las capas categóricas `ECOREGION` (149) y
`BIOME` (150), con la plantilla `RESOLVE`: 82 entradas en total (`tests/test_offline.py`). La app de Earth Engine lleva
una copia, que escribe `gee/build.py`.

**El índice topográfico de humedad.** Su fórmula en el catálogo es `TWI(elv,upa)`, las dos bandas de MERIT Hydro
(`sensors.parse_formula` la reconoce, `sensors.is_twi`), y sus constantes están en `sensors.TWI` (`area_scale`, los m²
de un km² de `upa`, y `min_tan_slope`, 0,001). `variable._twi` la calcula en la rejilla de la elevación, para que la
interpolación y la media de los píxeles mayores sean las del TWI; `twiImage` de `gee/core.js` hace las mismas llamadas
de Earth Engine en el mismo orden, y `tests/test_themes.py` las compara (`test_the_app_builds_the_twi_as_the_package`).

**Publicaciones del equipo.** Las páginas [Publicaciones](Publicaciones) y [Publications](Publications) listan
artículos del equipo, cada uno un apartado `###` con la pregunta que respondió (el título, que es lo que busca el
asistente), la cita con su DOI, un resumen con nuestras palabras y **Con MonitorEO**: las variables, las herramientas y
la petición para el asistente. `manual.LISTS` hace que la búsqueda se salte su introducción, y una pregunta que pide
artículos o ejemplos (`manual.EXAMPLES`) les da más peso. Para añadir un artículo, escribe su apartado en las dos
páginas con el mismo formato, en el tema de su variable principal.

**Temas.** `catalog.THEMES` agrupa las variables para los menús del complemento de QGIS y de la app de Earth Engine
(y el `theme` de `list_variables`): cada tema tiene sus variables (`indices`) y, si los hay, sus análisis propios
(`analyses`, por ejemplo `burn_severity` en `fire`). Cada variable va en un tema (lo comprueban `tests/test_themes.py` y
`check_change.py`); una funcionalidad de un tipo nuevo, como los modelos de distribución de especies, tiene su propio
tema en los dos menús. Un análisis de un tema está en todas las herramientas (lo comprueba `tests/test_burn_tools.py`):
la línea de comandos (`monitoreo burn`), el paquete de R, y el complemento de QGIS y la app de Earth Engine solo en su
tema (`theme_has` en `qgis/monitoreo_qgis/dock.py`, `themeHas` en `gee/ui.js`). Los mapas de la severidad los dibujan
`fire.map_style` (la banda `severity` y las clases de su índice, las del USGS del dNBR o las de Miller y Thode del
RdNBR, `fire.CLASSES`; o la rampa del RBR) y `fire.class_label` (la leyenda) en el asistente
(`report.map_style`) y en el complemento de QGIS, que lleva `monitoreo` sin `report.py`.

**Datos de Earth Engine por su ID y catálogo de la comunidad de GEE.** Fuera del catálogo, las herramientas calculan
cualquier imagen o colección de Earth Engine por su ID ([Conceptos](Conceptos#datos-de-earth-engine-por-su-id)):
`variable.py` tiene los tipos `collection` e `image` de una especificación (con `band`, `scale`, `offset`, `unit` y
`terrain`), `check_asset` (también una colección de teselas sin fechas, con `assets.first_date`) y `check_dates`
rechazan lo que no se puede calcular, `given_unit` da la unidad de los datos (`degree` con un `terrain`; vacía es no
indicada) y `_udunits_text` rechaza las unidades que no están en UDUNITS tras traducir `DIMENSIONLESS`, `UNIT_WORDS` y
`assets.UNITS`; `data_name` nombra los datos (ID, banda y `terrain`) en todos los títulos. Varias bandas combinadas en
cada píxel (`band_reducer`, `BAND_REDUCERS`: `sum` y `mean`): `check_bands` las comprueba antes de Earth Engine, con
las mismas palabras en todas las herramientas (también `customEntry` de `gee/core.js` y `check_data` del paquete de R),
`_combine` las suma o promedia solo donde todas tienen datos, en la proyección de la primera, y `band_text`,
`band_words` y `band_stem` las nombran en títulos, frases y ficheros; `tests/test_themes.py`
(`test_the_app_combines_bands_as_the_package`) compara la app con el paquete, y `qgis/test_bands_offline.py` prueba
**Combine bands** del complemento de QGIS. `services.make_spec` rechaza
un ID dado como `variable` antes que nada, y `_with_source_doc` añade `SOURCE_DOC` a la documentación de cada función
con `**source`; `catalog.unit_of` convierte en totales las sumas de tasas por mes, por día o por N días
(`RATE_UDUNITS`). `assets.py` lee qué es un ID (`describe`: `ee.data.getAsset` y `listImages`, y la ficha STAC del
catálogo de datos de Earth Engine, cuyas unidades traduce a UDUNITS con `UNITS`; una ficha que no se puede leer ahora se
vuelve a leer tras `RETRY` segundos, y los ID de ese catálogo sin ficha se citan con su página, `in_data_catalog`) y
cómo citarlo (`cite`, al que llama `references.of_asset`, que añade las líneas de crédito de `references.FAMILIES`:
Copernicus Sentinel, Copernicus DEM y Landsat). `community.py` lista el catálogo de la comunidad de GEE de
`community.json.gz`, una copia (comprimida) de su índice (`community_datasets.json` de
`samapriya/awesome-gee-community-datasets`, CC BY 4.0) sin sus tablas ni sus conjuntos de datos solo para *insiders*; se
actualiza con `python -m monitoreo.community`, que falla si el catálogo tiene un tema que no conoce `community.THEMES`
(sus nombres en español). `catalog.OTHER_THEMES` añade los temas `earth_engine` y `community` a los menús
(`services.themes`). Los informes y los README describen estos datos en `report.item_facts` (**Data**). Pruebas:
`tests/test_assets.py`, `tests/test_assets_tools.py` (las herramientas) y `tests/test_assets_qgis.py` (la ayuda ⓘ de
QGIS), sin Earth Engine. En las herramientas: `monitoreo asset` y `monitoreo community` (`cli.py`); las herramientas
`describe_asset`, `community_themes` y `community_datasets`, y `SOURCE_DOC` en la descripción de cada herramienta con
`band` (`mcp_server.py`); `mo_asset()`, `mo_community_themes()` y `mo_community()` (R); `data_block` en
`qgis/monitoreo_qgis/dock.py`; y, en la app de Earth Engine, `customEntry`, `assetInfo` y `fromCollection` de
`gee/core.js`, que comparan con Python `tests/test_gee.py` (en Earth Engine) y `tests/test_themes.py` (unidades, errores
y el panel, sin Earth Engine). La app lleva una copia reducida del índice en `gee/catalog.js` (`community_index` de
`gee/build.py`): reconstrúyela después de actualizar el índice.

**Las fechas de los datos.** `coverage.py` da las colecciones de Earth Engine de cada variable con las fechas de sus
imágenes y sus títulos cortos (con el nivel de producto), de la copia del índice del catálogo de datos de Earth Engine
(`eecatalog.json.gz`, que se actualiza con `python -m monitoreo.eecatalog`; el Landsat del catálogo son sus cuatro
colecciones, Landsat 7 hasta el 2003-05-31): `coverage.check`, al que llama `variable.specs` para cada spec (también las
de las condiciones de `where` y las de las recetas), rechaza un periodo antes de la primera imagen, en un hueco entre
las colecciones o después de hoy (`coverage.refused`, que usa también `steps.map_steps` para ofrecer solo los mapas de
los pasos con imágenes) y avisa de los días sin ellas (los de una condición de `where` empiezan por *where, the
condition on ...*: `coverage.labelled`); `services._cited` recoge esos avisos (`coverage.collect`) en `warnings` de las
respuestas y los datos de sus valores (`coverage.used`, desde `make_spec`) en `data_source`, que `charts` escribe bajo
las gráficas y `report.item_facts` en **Data source** y **Warnings** ([Conceptos](Conceptos#las-fechas-de-los-datos)).
Las demás herramientas los pasan: `_notes` de `mcp_server.py`, `data_warnings` de `assistant.py`, `_data_warnings` de
`cli.py`, `notes_label` y `result_warnings` del complemento de QGIS, `cited`, `answer` y `coverage.noted` (`mo_image()`)
de R, y en la app `checkPeriod`, `notes`, `withNotes` y `sourceText` de `gee/core.js` (el panel de `gee/ui.js` guarda
las de cada cálculo, `runNotes`), desde la clave `coverage` de `gee/catalog.js` (`coverage.app_index`: reconstrúyela con
`python gee/build.py --indexes-only` después de actualizar el índice). Pruebas: `tests/test_coverage.py` (también la
app, en Node) y `qgis/test_dates_offline.py`.

**Modo restringido, registros y fallos graves.** earthengine-api avisa (un `UserWarning` de `ee/data.py`) cuando una
respuesta de Earth Engine dice que el proyecto está en modo restringido (cabecera `x-earth-engine-quota-status`,
`parallelism_restricted`); `services.watch_quota` envuelve `warnings.showwarning` para anotarlo (y lo escribe como mucho
cada 5 minutos) y `services.quota_warning` da su texto para el proyecto conectado (cuenta compartida o propio), que
pasan `mcp_server.tool` (`quota_warning` en las respuestas, y al final de los errores de las herramientas que
calculan), `assistant.py` (un aviso y el modelo), `_quota_notice` de `cli.py`, `quota_text` del complemento de QGIS y
`quota_check` de R. El intermediario (`broker/main.py`, `restricted`) pide a Earth Engine una constante
(`value:compute`) con un token de monitoreo-public cada `QUOTA_TTL` (600 s) y lee esa cabecera: `/usage` da
`restricted` (`null` si no puede preguntarlo; también `true` cuando Earth Engine ha contado toda la cuota,
`quota_reached`) y, mientras es `true`, 0 de lo que queda (`left_hours`, `project_left_hours`), pero sigue dando
tokens. Las herramientas ya no leen `/usage` ni muestran los EECU gastados (se quitaron `services.eecu_usage`,
`eecu_warning`, `monitoreo eecu`, la herramienta `eecu_usage` del MCP, `mo_eecu()` y las barras del asistente y de QGIS:
su cuenta no era la de Earth Engine y confundía): el aviso del modo restringido sale de las respuestas de Earth Engine a
los cálculos (`services.watch_quota`). «Send the logs» (`logs.py`) ajusta la petición al formulario en `BODY_BYTES` (respondía HTTP 413 por
encima de unos 32,7 KB, medido el 2026-11-19): `collect` compacta los registros (`compact`: avisos repetidos,
reintentos de googleapiclient) y los corta por el tamaño de la petición (`size`), para que lo que ve el usuario sea lo
que se envía. El servidor MCP activa `faulthandler` (también `-X faulthandler` cuando lo arranca el asistente), y
`Assistant._until_closed` anota la llamada durante la que se paró solo (`stopped_text`). Pruebas:
`tests/test_restricted_mode.py`, `tests/test_logs.py`, `tests/test_assistant.py`.

**Capas categóricas.** Las ecorregiones y los biomas de RESOLVE Ecoregions 2017 (`ECOREGION` y `BIOME`, sensor
`RESOLVE`, tema `ecosystems` de `catalog.THEMES`; [Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)) son
entradas con `classes`, la clave de su tabla de clases en la sección `classes` de `catalog.json`: `ecoregions` (847
filas: el ECO_ID de cada ecorregión y Roca y hielo, 0, con su nombre, su color y su bioma, `group`) y `biomes` (15
filas: los 14 biomas y Roca y hielo, 99, un código de MonitorEO, con su nombre, su color y su nombre en español,
`name_es`). `monitoreo/categorical.py` lo hace todo: `image` rasteriza los polígonos (el ECO_ID de cada píxel) y saca el
bioma del ECO_ID con la tabla (`remap`), con la clase mayoritaria en píxeles más del doble de grandes que 1 km;
`legend` y `vis` dan la leyenda y los colores de los mapas (`services._class_map`, con las clases de la región de
`present`); `condition`, `keep` y `text`, las condiciones de `where` con `classes` o `exclude`; `check_stats` y
`check_options` rechazan los estadísticos y los remuestreos que mezclarían las clases; `find`, la búsqueda de
`list_classes`. `classes.mode_of` da el modo `classes` de `area_by_class` (y `classes.by_group`, las hectáreas de cada
bioma), `services.zones_of` las zonas por clase y `readme.py`, `report.py` y `publish.py` describen los códigos (sin
unidad: `catalog.CLASS_UNIT`, `[class]`, no tiene nombre en UDUNITS, `NO_UDUNITS`). La app de Earth Engine tiene lo
mismo en `gee/core.js` (`isCategorical`, `categoricalImage`, `classVis`, `categoryLegend`, `classCondition`, `classKeep`,
`classZone`, `classAreaLegend`...). Pruebas: `tests/test_categorical.py` (sin Earth Engine: la tabla, el módulo, las
herramientas y la app con node) y los casos de `tests/test_gee.py` con `ref` 149 y 150 (con Earth Engine).

**Biomas, `within` y el sistema de coordenadas.** `areas.check` comprueba una región antes de preguntar nada a Earth
Engine (también su `within`, y los códigos de `biome_id` con `biome_codes`). Un bioma es la unión de sus ecorregiones,
las de `catalog.ecoregions_of_biome` (las de la tabla de clases, para que Roca y hielo sea el 99 y no el 11 de los
datos), disuelta con una tolerancia de 100 m (`BIOME_MAX_ERROR`); con `within`, solo se unen las que tocan esa región,
y `_within` deja la parte de cada polígono dentro de ella. `areas.auto_crs` (y `crs_for`, sin Earth Engine) elige el
sistema de las estadísticas y las rejillas: la zona UTM del centro o, si la región abarca más de `WIDE_DEGREES` (40)
grados de longitud, `GLOBAL_CRS` (EPSG:6933 por su WKT, porque Earth Engine no entiende el código; `GLOBAL_CRS_CODE` y `crs_name` lo nombran a los usuarios, `crs_code` lo identifica con GDAL); lo usan `timeseries.region_crs` y
`services._grid`, y la app, `regionCrs` de `gee/core.js`. `references._region` cita RESOLVE con un bioma, y los datos
de la región de `within`; `report.region_text` nombra las ecorregiones de una lista por su nombre. Pruebas:
`tests/test_regions.py` (sin Earth Engine) y los casos de `tests/test_gee.py` con biomas.

**Sugerencias y errores.** `about.feedback(tool, version)` da los enlaces del botón **Suggest a change or report an
error**: las plantillas de GitHub de `.github/ISSUE_TEMPLATE` (error y sugerencia, con los campos `tool` y `version`
rellenos desde la URL) y el formulario anónimo de Google del equipo (cuenta everest@go.ugr.es; sin iniciar sesión, sin
correo y sin archivos, para que siga siendo anónimo). Si cambian las preguntas del formulario, actualiza
`about.FORM_FIELDS` (los ids `entry.`, en la vista previa del formulario, `FB_PUBLIC_LOAD_DATA_`) y `about.TOOLS`.

**Color verdadero.** El color verdadero de las imágenes de una variable
([Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)) se calcula con ellas, no aparte. `sensors.RGB` tiene las
bandas roja, verde y azul de cada sensor con su escala y desplazamiento (Sentinel-2, Landsat, y `MOD09GA` y `MYD09GA`
de la frecuencia de nubes), y `sensors.rgb_of(entry)` dice si una variable las tiene. Con `rgb=True`,
`sensors.collection` (y `scf_collection`, `cf_collection`) las añade a cada imagen, enmascaradas donde la variable no
tiene datos (`_with_rgb`), para que sean los mismos píxeles. `composite` las agrega con la métrica (sus `bands`) y, con
`max` y `min`, las toma de la imagen del extremo de la variable (`MOSAICS`, con `qualityMosaic`);
`composite.check_rgb_metric` y `variable.check_rgb` rechazan, sin Earth Engine, lo que no tiene colores.
`variable.image(spec, region, res, rgb=True)` da las bandas `red`, `green` y `blue`; `maps.rgb_vis` las estira juntas
(`RGB_STRETCH`, los percentiles 2 y 98; `RGB_RANGE`, de 0 a 0,3, sin calcularlos), y las herramientas llaman a
`services.rgb_map`, `download_rgb` y `has_rgb` (el campo `rgb` de `list_variables` y `describe_variable`). Citan sus
datos, no la fórmula (`references.RGB`), y el visor todavía no los publica (`publish._results`). En el complemento de
QGIS, `maps_work` (`dock.py`) calcula el índice y su color verdadero con las mismas opciones, el color verdadero con el
tamaño de píxel del índice; en el asistente, **Layer** pide `/api/map/step` con `rgb` (`Assistant.step_map`: `rgb_map`
con los argumentos del mapa, con su clave más `|rgb`; cada uno sin `quick`, estirado entre los percentiles 2 y 98 de su
propia reflectancia, de uno en uno), y `report.map_view` dibuja **Both** como dos capas. La
app de Earth Engine tiene lo mismo en `gee/core.js` (`RGB`, `rgbOf`, `checkRgb`, `image(..., rgb)`, `rgbVis`), con los
mismos mensajes. Pruebas: `tests/test_rgb.py` (los servicios, sin Earth Engine) y el color verdadero de
`tests/test_ee.py` (con él), `tests/test_rgb_tools.py` (línea de comandos y servidor MCP),
`tests/test_assistant_rgb.py`, `tests/test_rgb_qgis.py` y `qgis/test_rgb_offline.py` (complemento de QGIS, ver
[Plugin de QGIS](#plugin-de-qgis)),
`tests/test_rgb_gee.py` (la app: los mismos rechazos que Python, con node, y `monitoreo_app.js` al día), los casos
`rgb_*` de `tests/test_gee.py` (el estiramiento de la app y el de Python, con Earth Engine) y, en R,
`r/monitoreo/tests/testthat/test-monitoreo.R`.

**Colores de los mapas.** Toda rampa de colores se estira entre los percentiles `maps.STRETCH = (1, 99)` de los valores
del mapa en la región ([Conceptos](Conceptos#colores-de-los-mapas)); el color verdadero, entre los de `maps.RGB_STRETCH
= (2, 98)`. `maps.check_percentiles(percentiles, default=None)` comprueba, antes de Earth Engine, los que da el usuario
(una lista o tupla de dos números, o un texto como `'1,99'` o `'2 98'`; 0 ≤ bajo < alto ≤ 100; si no, `ValueError`), y
todos los servicios lo llaman al empezar. `maps.ordered(vmin, vmax, given, what)` rechaza con un `ValueError` un solo
extremo dado que pasa del otro, el de su percentil (la rampa se pintaría al revés); en la pendiente, la z y la
diferencia, el otro extremo es su simétrico en torno a 0. `download_trend`, `download_comparison` y `download_rgb`
también toman `percentiles`, `vmin` y `vmax`. El reductor es `ee.Reducer.percentile([lo, hi], ['lo', 'hi'])`
(`maps._reducer`): las salidas tienen nombre, `value_lo` y `value_hi` (del color verdadero, `red_lo`, `red_hi`...),
porque las de Earth Engine para un percentil con decimales (2.5) no son obvias. `maps.vis_params(..., percentiles=None,
describe=False)` y `maps.rgb_vis(...)`, con `describe=True`, devuelven la rampa y cómo se estiró: `maps.stretch_of(over,
(lo, hi), vmin_given, vmax_given, catalog=False)` da `{'method': 'percentiles' | 'given' | 'mixed' | 'catalog' |
'fixed', 'percentiles': [lo, hi], 'text'}` (`maps.stretch_text`, su texto), que es el `stretch` de los resultados de
`map_layer`, `map_figure`, `rgb_map`, `trend_map`, `compare_map`, `download_image`, `download_rgb`,
`download_comparison` y `timelapse`. `report.colours_text` lo pone en los hechos del README (*Colours*), `report._how`
en las leyendas de los informes, `publish` en las del visor (`legend['how']`, con los percentiles `p_low` y `p_high` de
cada banda) y `assistant.stretch_text` en las de la página del asistente. `maps.frame_ranges(images, geom, scale,
percentiles)` da el rango `(lo, hi)` de cada fotograma o paso en una sola petición (`getInfo`), `(None, None)` si no
tiene valores, y `maps.frame_stretch(ranges, percentiles, vmin_given, vmax_given)` dice cómo se estiraron (`per_frame`;
`catalog` si falta en todos, o los que no tienen valores en `catalog_frames`, desde 1): lo usan `services.timelapse`
con `same_colours=False` (por defecto, una sola rampa para todos los fotogramas, del menor al mayor de esos rangos:
`maps.union`, o, si Earth Engine no puede calcularlos, la del mapa de `animation.range_image`; y siempre con `vmin` y `vmax`;
`frames[i]` lleva su `min` y su `max`, y `animation.frames` y el GIF, una rampa por fotograma) y
`notebook.time_slider`. `trend_map` y `compare_map` hacen simétricas la pendiente, la z y la
diferencia; la tau, el p_value, las clases, la severidad y el RBR (`fire.RBR_RANGE`) tienen rangos fijos. En el
asistente, el recuadro *Colours* pide `/api/map/range` (`Assistant.set_range`), que rehace el mapa del resultado con sus
`percentiles`, `vmin` y `vmax` y los guarda en él (`item['range']`), y `Assistant.map_call` se los pasa a los mapas de
sus pasos. En QGIS, `ColourRange` (los campos de cada grupo) y `restretch` (`dock.py`); en la app, `colourRange` y
`stretchText` (`gee/ui.js`) y `mo.STRETCH`, `mo.checkPercentiles`, `mo.checkRange`, `mo.stretchReducer`, `mo.stretchOf`,
`mo.frameRanges` y `mo.frameVis` (`gee/core.js`). Pruebas: `tests/test_stretch.py` (todas las herramientas, sin Earth
Engine), `tests/test_stretch_gee.py` (la app, con node), `tests/test_animation.py`, `tests/test_notebook.py`,
`tests/test_assistant.py` y `qgis/test_parameters_offline.py`.

Detalles del cálculo, en el código:

- `FIXES` en `catalog.py`: la escala del LAI de MCD15A3H es 0.1, no 0.01.
- La escala y el desplazamiento de las bandas se aplican antes de la fórmula (EVI, el albedo y la clorofila de
  Sentinel-2 necesitan reflectancias, no las bandas sin escalar).
- Los nombres de banda de las fórmulas se comparan sin mayúsculas (`LST_day_1km` de las entradas 15 y 16).
- Los valores de bandera de MODIS (p. ej. 250 = nube en `NDSI_Snow_Cover`) se descartan siempre.
- Landsat 7 solo se usa hasta el 31-5-2003, como dice el catálogo.
- Las tablas de clases de RESOLVE salen de la tabla de atributos de su shapefile, con el bioma de cada ecorregión tal
  como lo dan los datos (p. ej. el ECO_ID 316, manglares de Godavari-Krishna, en el bioma 13); los colores de 8
  ecorregiones (ECO_ID 204, 245, 259, 286, 316, 317, 453 y 763) son los que fija el ejemplo del catálogo de Earth Engine,
  porque los del *asset* pueden ser más antiguos.
- WDPA cambió su esquema en Earth Engine: el ID es ahora `SITE_ID` (antes `WDPAID`).
- Las tablas públicas de Earth Engine que MonitorEO deriva de datos de otros (los mares de Marine Regions,
  `monitoreo.seas`, y los municipios del IGN, `monitoreo.municipalities`) llevan, en cada elemento y en el *asset*, su
  fuente, cita, licencia y modificaciones (`monitoreo.tables`), como pide la CC BY 4.0: una exportación de Earth Engine
  conserva las propiedades de los elementos, no las del *asset*. `upload` las escribe; para una tabla que no las tiene,
  `python -m monitoreo.seas attribute --project ee-ugr-default-project` (o `monitoreo.municipalities`) la exporta con
  ellas y la sustituye, sin su descarga. Si MonitorEO cambia cómo se hace una tabla, cambia también sus
  `MODIFICATIONS`.

## Pruebas

```bash
PYTHONPATH=src python -m pytest tests -q -m "not ee"   # sin Earth Engine ni red
EE_PROJECT=mi-proyecto pytest -m ee                  # con Earth Engine (la app de gee, con npm install en gee)
```

GitHub pasa las pruebas sin conexión en cada pull request y en cada subida a `main` (flujo **Tests**,
`.github/workflows/tests.yml`), con los paquetes de `environment.yml` de conda-forge y sin la wiki: allí se saltan las
pruebas que necesitan su clon. Su trabajo **R tests** pasa las del paquete de R, sin Earth Engine. A mano:

```bash
RETICULATE_PYTHON=$(which python) PYTHONPATH=$PWD/src Rscript -e 'pkgload::load_all("r/monitoreo"); testthat::test_dir("r/monitoreo/tests/testthat")'
```

Las pruebas usan el código de `src/` del clon aunque el entorno tenga instalada la versión de GitHub. Si hay paquetes
instalados con `pip install --user`, añade `PYTHONNOUSERSITE=1` (ver [Problemas frecuentes](Problemas-frecuentes)).

Para probar la línea de comandos o el servidor MCP con cambios sin publicar:
`PYTHONPATH=src python -m monitoreo.cli mcp --no-update` (o `pip install -e .` en un entorno aparte, que ni
`monitoreo mcp` ni eHabitat+ actualizan). El asistente, igual: `PYTHONPATH=src python -m monitoreo.cli assistant --no-update`.

En el asistente, el modelo solo ve las respuestas de `list_variables`, `describe_variable` y
`find_protected_areas` (`ADVICE` en `assistant.py`) y las de las exportaciones a Google Drive y `task_status`
(`TASKS`, sin valores: el identificador y el estado de la tarea); las de las herramientas de cálculo y de descarga
(`RESULTS`) van a la página y al informe, y el modelo recibe un acuse sin valores. La herramienta `manual` no es del
servidor MCP: la responde el asistente con `manual.search`, que busca en esta wiki (descargada de
`raw.githubusercontent.com/wiki/...` a `~/MonitorEO/wiki`); por eso lo que se escriba aquí es lo que el asistente sabe
de MonitorEO. `OTHER_TOOLS` reconoce las peticiones para otras herramientas, y `fix_links` cambia los enlaces a la
wiki que no existen. `tests/test_assistant.py` lo comprueba con un modelo de
prueba. Las instrucciones del modelo (`PROMPT`, con la guía de sensores y la lista de variables del catálogo) están
en el mismo fichero y se actualizan con el paquete.

La página se abre en una ventana propia con [pywebview](https://pywebview.flowrl.com) (WebKit en macOS, WebView2 en
Windows, Qt WebEngine o GTK en Linux): `run` arranca el servidor en un hilo y la ventana en el principal, y cerrarla para el
servidor (si hay un cálculo en marcha, pywebview pregunta antes: el evento `closing` pone `confirm_close`, y
`WINDOW_TEXTS` traduce la pregunta y el menú de macOS; la página no muestra entonces **Close the assistant**); sin pywebview, o si no puede abrirla, usa el navegador (`--browser` lo fuerza). La actualización al
arrancar (`_update_in_window` en `cli.py`) muestra una ventanita mientras pip instala y después arranca el asistente
en otro proceso, porque pywebview solo arranca una vez en cada uno. Los mapas de la página usan
[Leaflet](https://leafletjs.com) 1.9.4, copiado en `ui/vendor/leaflet` (licencia BSD-2) para que funcione sin
depender de un CDN, con las teselas de Earth Engine de `map_layer`, `trend_map` y `compare_map` (el visor de resultados hace lo mismo:
OpenLayers, proj4, geotiff.js y Vega están copiados de sus paquetes de npm en `viewer/assets/vendor`, con sus
licencias y el SRI de esos ficheros, que comprueba `tests/test_publish.py`); los resultados sobre regiones
(`PERIOD_MAP`) traen además el mapa de la mediana de su periodo, o de su último año si es más largo (`Assistant.period_map`: `map_layer` con
`quick=False` y `preview=False`, solo las teselas, sin vista previa, con sus colores entre los percentiles 1 y 99 de
sus valores: `Assistant.map_call`; si Earth Engine no puede calcularlos, la rampa del catálogo; `quick` está oculto al
modelo como los argumentos de `HIDDEN`). Los mapas de cada paso (`steps.map_steps`, con las ventanas de
`composite.windows` y `composite.bins`, las mismas de las series) se hacen al elegirlos en la página
(`/api/map/step`, `Assistant.step_map`), todos con el rango del mapa del resultado (`assistant.common_range`: el de
todo el periodo, sus percentiles 1 y 99, o el rango que el usuario eligió para el resultado, `/api/map/range`), para
poder compararlos como los fotogramas de una animación; los mapas de clases, el color verdadero, las partes de una
tendencia y las métricas de `animation.TOTALS` (suma, recuento y días, cuyo rango del periodo sería tantas veces mayor
como sus fechas) mantienen cada uno sus propios colores (sus percentiles 1 y 99). El plugin de QGIS ofrece los mismos pasos en las ventanas de sus
series y tendencias (`result_maps` en `dock.py`), pero como GeoTIFF (`download_image` y `download_trend`), con la
rampa del primer mapa del resultado aplicada en QGIS (**Same colours in every map of a series**, marcada por
defecto) o, sin marcar, cada uno con su rampa. Si los percentiles fallan en cualquier mapa, `maps.vis_params` usa también
la rampa del catálogo. El valor y la serie
de un píxel son `region_stats` y `time_series` con `{"point": [lon, lat]}`. **Add this view to the report** compone en
el servidor (`report.map_view`, con Pillow) las teselas del fondo y las de Earth Engine del encuadre, con el píxel
marcado y los créditos, en un PNG que va dentro del informe.

Los instaladores están en `installer/`: `macos/instalar.sh`, `linux/instalar.sh` y `windows/instalar.bat` (guardado con los finales de
línea de Windows, `-text` en `.gitattributes`, y sin acentos). Instalan el `environment.yml` de `main` con micromamba
en `~/MonitorEO/entorno`, crean el acceso del Escritorio (en Windows, un acceso con el mismo nombre) y abren el asistente con `python -s -m monitoreo.cli
assistant`, sin terminal: en macOS, la app `MonitorEO AI Assistant.app` (un `Info.plist` y un script; como la crea el
propio ordenador, no está en cuarentena y no hace falta firmarla); en Windows, un acceso a `pythonw.exe`. Sin
terminal, los mensajes van a `~/MonitorEO/assistant-output.log`. Se descargan de
`raw.githubusercontent.com` con las órdenes de una línea de [Asistente](Asistente#instalación) (lo que descarga curl no
queda en cuarentena en macOS ni con la marca de Internet en Windows, así que no los bloquean por no estar firmados) o
en zip: el flujo `.github/workflows/installers.yml` los comprime (`asistente-monitoreo-macos.zip`, como
`Install the MonitorEO AI assistant.command` con el permiso de ejecución, y `asistente-monitoreo-windows.zip`, con
`Install the MonitorEO AI assistant.bat`) y los adjunta a cada release; la wiki los enlaza en
`releases/latest/download/`. Para adjuntarlos a una release que ya existe: *Actions > Assistant installers > Run
workflow*, con su etiqueta. Para que macOS y Windows abran los zips sin avisos habría que firmarlos (en macOS, con un
certificado Developer ID de Apple y su notarización). Para probar el de macOS sin tocar tu carpeta:
`HOME=/tmp/prueba bash installer/macos/instalar.sh` (la app que abre al final usa tu `HOME` de verdad, porque macOS
no le pasa el de la orden: ciérrala).

El de Windows comprueba que `micromamba.exe` arranca: necesita el runtime de Visual C++ (`MSVCP140.dll`,
`VCRUNTIME140.dll`...), que un Windows recién instalado no tiene (el error `0xC0000135`). Si falta, copia junto a
`micromamba.exe` las DLL del paquete `vc14_runtime` de conda-forge (un `.conda`: un zip con un `.tar.zst`, que abre
el `tar` de Windows 11), solo si las firma Microsoft (`Get-AuthenticodeSignature`), sin instalar nada en el sistema.
Instala con `CONDA_PKGS_DIRS=%SystemDrive%\MonitorEO-pkgs`, que borra al terminar: micromamba guarda los paquetes bajo
la dirección de su canal (`pkgs\https\conda.anaconda.org\conda-forge\win-64\...`) y, en la carpeta del usuario,
algunas rutas pasan de los 260 caracteres de `MAX_PATH` (las rutas largas de Windows necesitan un administrador); allí
la más larga tiene 234 con cualquier nombre de usuario. Por lo mismo el entorno lleva `matplotlib-base` y no
`matplotlib`, que en Windows trae PySide6 y Qt (`qt6-main`, con rutas de 261 caracteres para un usuario de 6 letras), que no
usa. El acceso del Escritorio abre el asistente con `pythonw.exe`, sin consola: `update._pip` da a pip un stderr
(su stdout), porque `subprocess` le daría si no una tubería cerrada, en la que escribir hace que acabe con el estado
120 aunque haya instalado el paquete. Se probó en un Windows 11 recién instalado en una máquina virtual (UTM en un
Mac), con un usuario administrador.

El icono de la app, del acceso de Windows y del lanzador de Ubuntu es el logotipo del plugin de QGIS
(`qgis/monitoreo_qgis/icon.png`, de 64 px) dibujado otra vez a más resolución, con su geometría y sus colores y las
esquinas transparentes: `installer/icons/make_icons.py` (con Pillow; el `.icns`, solo en un Mac, con `iconutil`)
escribe `monitoreo-assistant.icns`, `.ico` y `.png` en `installer/icons`, de donde los descargan los instaladores.

El de Ubuntu (`linux/instalar.sh`, para 22.04, 24.04 y 26.04 LTS, en x86_64 y aarch64) se baja con `wget`, que
Ubuntu trae siempre (curl no), y no va en zip: el gestor de archivos de Ubuntu no ejecuta scripts. Añade al
`environment.yml` `pyqt6-webengine` y `qtpy`, porque pywebview necesita en Linux Qt WebEngine (el entorno no lleva
Qt: tiene `matplotlib-base`, matplotlib sin él), y escribe el lanzador `entorno/bin/monitoreo-assistant`, con el que se abren
`~/.local/share/applications/monitoreo-assistant.desktop` y su copia del Escritorio (de confianza con
`gio set ... metadata::trusted true`, para que Ubuntu la abra). El lanzador elige PyQt6 (`QT_API`), X11 (XWayland en
Wayland) y `RESOURCE_NAME=monitoreo-assistant`, que da a la ventana el `WM_CLASS` del `.desktop` (si no, es
`cli.py` y el dock no la asocia a su icono), y quita el sandbox de Chromium (`QTWEBENGINE_DISABLE_SANDBOX=1`): su
filtro seccomp mata el proceso de la página (SIGSYS) con kernels y glibc recientes, y Ubuntu 24.04 solo da los user
namespaces a los programas con perfil de AppArmor; la ventana solo muestra la página local del asistente. El job
`linux` de `installers.yml` lo prueba en Ubuntu 22.04 y 24.04 (también en cada push que cambie `installer/`,
`environment.yml` o el flujo): lo instala, abre el asistente en una pantalla virtual (Xvfb) y comprueba que la
captura no está en blanco. En local, con Docker y una imagen `ubuntu:24.04` con `wget`, `xvfb`, `x11-utils` e
`imagemagick`, como un usuario que no sea root.

La versión de Ollama que instala el asistente es `OLLAMA` en `engine.py`, con el tamaño y el SHA-256 del fichero de
cada sistema en `ASSETS` (el `digest` de cada fichero en
`https://api.github.com/repos/ollama/ollama/releases/tags/<versión>`). Quien ya tiene instalada otra versión la sigue
usando (`Engine.installed`); la nueva se descarga cuando no hay ninguna.

## Plugin de QGIS

**Generar el zip** a mano: `python qgis/build_plugin.py` (descarga las dependencias, así que necesita
internet; queda en `dist/`). El zip lleva dentro `monitoreo` y la librería de Earth Engine con sus dependencias
(Python puro, válido en Windows, macOS y Linux). Con `bandit` y `detect-secrets` instalados, lo analiza como
plugins.qgis.org y falla si el plugin o `monitoreo` tienen algún hallazgo.

**Probarlo sin ventana** con el Python de QGIS (calcula en Earth Engine):

```bash
PYTHONNOUSERSITE=1 PYTHONPATH=src EE_PROJECT=mi-proyecto /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python qgis/test_plugin.py
```

Sin Earth Engine, `qgis/test_rgb_offline.py` comprueba los controles y las capas del color verdadero (**Layer** en el
grupo Map y en la ventana de una serie, **Both**, el Controlador temporal, las teselas cuando no se puede descargar el
GeoTIFF) con los servicios de mapas simulados, sin pantalla, en unos segundos (`earthengine-api` del `ext/` que hace
`build_plugin.py`, o del `PYTHONPATH`):

```bash
PYTHONNOUSERSITE=1 PYTHONPATH=src /Applications/QGIS-final-4_0_3.app/Contents/MacOS/python qgis/test_rgb_offline.py
```

En Linux también funcionan con el QGIS 4 de conda-forge, con el `python` de su entorno (activado) y
`PYTHONPATH=src:$CONDA_PREFIX/share/qgis/python`. QGIS encuentra su propio prefijo (sus proveedores, como WMS); para otro,
define `QGIS_PREFIX_PATH` (`qgis/qgis_prefix.py`). Acaban con `os._exit(0)` tras `OK`, porque allí QGIS puede fallar mientras Python desmonta sus ventanas.

`qgis/test_landcover_offline.py`, igual, comprueba el grupo **Land cover mask** (antes de **Variable**, los años de cada
mapa, los usos que se quitan o se conservan y la condición de `where` que manda cada cálculo). La tabla de las máscaras de usos del
suelo es la sección `landcover` de `catalog.json` (`src/monitoreo/landcover.py`, `landcoverKeep` y las demás en
`gee/core.js`, copiada a `gee/catalog.js` por `build.py`); `tests/test_landcover.py` la comprueba, sin Earth Engine, y
tres casos de `tests/test_gee.py`, con él.

`qgis/test_period_offline.py`, igual, comprueba el botón **Whole record** con todas las variables del catálogo y la búsqueda
de la lista **Variable**.

`qgis/test_effis_offline.py`, igual, comprueba las áreas quemadas de EFFIS (la búsqueda, con sus avisos, y **or its ID**, con un ID
que no existe) con un EFFIS simulado.

`qgis/test_perimeter_offline.py`, igual, comprueba el perímetro de la superficie quemada en el grupo de la severidad
(**Perimeter**, **Burned from** y **smallest**, el RBR sin valor rechazado, la capa de polígonos, **Save perimeter…** y
la capa elegida como región). El cálculo es `fire.perimeter` (`burnPerimeter` en `gee/core.js`):
`tests/test_burn_perimeter.py` lo comprueba sin Earth Engine, y los casos `burn_perimeter` de `tests/test_gee.py`, con
él, en Python y en la app.

**Publicar una versión**, justo después de fusionar cada pull request que cambie lo que reciben los usuarios (lo que
hay en `src/`, `qgis/`, `r/` o `gee/`, o el catálogo; decisión del equipo de 2026-11-09): el complemento de QGIS solo
llega a sus usuarios con una versión. Los cambios de documentación, pruebas o flujos esperan a la siguiente, y una
pila de pull requests fusionados juntos lleva una sola versión, tras el último:

**Una versión a la vez** (decisión del equipo de 2026-11-27): dos versiones empezadas a la vez tomarían los mismos
números, la misma rama y la misma etiqueta. Antes de empezar una, comprueba que no hay otra en curso
(`gh pr list --state open --search "head:release-"`, `git ls-remote --heads origin 'release-*'`). La versión del
complemento sube un paso sobre la última etiqueta de GitHub
(`git ls-remote --tags --sort=-v:refname origin 'v*' | grep -v '\^{}' | head -1`), y la del paquete un paso sobre la suya en `main`.
Si hay una en curso, espera a su fusión; un pull
request fusionado antes de que esa versión fusione `main` entra en ella. Sube la rama de la versión y abre su pull
request en cuanto tengas su commit: así la ven los demás. El comprobador falla si la etiqueta ya existe, si no es
posterior a la última o si hay en GitHub otra rama `release-*` empezada antes.

1. Una rama `release-<versión del complemento>` desde `origin/main` al día, con un solo commit que sube un paso de
   parche las dos versiones: la del complemento, `version=` en `qgis/monitoreo_qgis/metadata.txt`, y la del paquete,
   en `pyproject.toml`, `src/monitoreo/__init__.py` y `r/monitoreo/DESCRIPTION` (las tres iguales; ver
   [Paquetes de Python y R](#paquetes-de-python-y-r)), y pone la fecha de hoy en `__released__` de
   `src/monitoreo/__init__.py`, la que las herramientas muestran junto a su versión (las pruebas fallan si no es la del
   título de la versión), y las lleva a la copia de la app de Earth Engine con `python gee/build.py --about-only`
   (sin Earth Engine: `gee/catalog.js` y `gee/monitoreo_app.js`). El mismo commit da a la versión sus líneas en el registro de
   cambios del `README.md`: `### Unreleased` pasa a ser el título de la versión,
   `### [v<versión del complemento>](https://github.com/monitoreo-obsnev/monitoreo/releases/tag/v<versión del complemento>) · <fecha> · package <versión del paquete>`,
   tras comprobar sus líneas frente a lo fusionado desde la última etiqueta (`git log --oneline <etiqueta>..origin/main`).
   Asunto del commit:
   `monitoreo <versión del paquete> and QGIS plugin <versión del complemento>: <lo que reciben los usuarios>`.
2. Comprueba lo que comprobarán los flujos: las pruebas sin conexión (`tests/test_changelog.py` falla si el registro
   de cambios no tiene la versión nueva), `python .github/changelog.py notes v<versión>` (las notas que tendrá la
   release en GitHub), `python qgis/build_plugin.py` (con `bandit` y
   `detect-secrets` instalados hace el mismo análisis de seguridad que plugins.qgis.org) y que `metadata.txt` no tenga
   ningún `%`.
3. Abre el pull request de la release contra `main`, como cualquier otro cambio, y fusiónalo cuando esté listo y el
   flujo **Tests** esté en verde. Si `main` ha avanzado entretanto, fusiónalo antes en la rama y revisa otra vez las
   líneas del registro de cambios. Nada se sube directamente a `main`.
4. Tras la fusión, crea en el commit de la fusión una etiqueta anotada con la versión del complemento y súbela:
   `git tag -a v0.3.16 -m "MonitorEO 0.3.16"` y `git push origin v0.3.16`. El flujo crea la release. Claude la
   etiqueta siempre así. También vale publicarla en GitHub (*Releases > Draft a new release*, etiqueta nueva sobre ese
   commit, *Publish release*), pero GitHub crea entonces una etiqueta ligera, sin autor ni mensaje.
5. Unos minutos después, el flujo `.github/workflows/qgis-plugin.yml` (pestaña *Actions*) genera el zip en GitHub
   (su `metadata.txt` lleva el registro de cambios de las últimas versiones, que muestra el gestor de complementos de
   QGIS), escribe las notas de la release con sus líneas del registro de cambios, adjunta el zip y, si el repositorio
   tiene el secreto `QGIS_PLUGINS_TOKEN`, lo sube a
   [plugins.qgis.org](https://plugins.qgis.org/plugins/monitoreo_qgis/), donde pasa el análisis de seguridad y la
   aprobación antes de publicarse. Falla si la etiqueta no coincide con `version=` (`0.2` y `v0.2.0` valen para
   `0.2.0`). El flujo `installers.yml` adjunta los instaladores del asistente, y Zenodo archiva la release como una
   versión nueva, con su DOI, con los metadatos de `.zenodo.json`.

Para adjuntar el zip a una release que ya existe: *Actions > QGIS plugin > Run workflow*, con su etiqueta.

**Sus descargas**, día a día y comparadas con los plugins de su edad:
[Estadísticas de uso del plugin de QGIS](Descargas-del-plugin-de-QGIS). Las recoge cada día la acción *Plugin stats*
(`.github/plugin_stats.py`), que las guarda en la rama `plugin-stats`.

## Paquetes de Python y R

La versión está en `pyproject.toml`, `src/monitoreo/__init__.py` y `r/monitoreo/DESCRIPTION`. Se instalan desde
GitHub (rama `main` o una etiqueta), así que un cambio llega a quien instala desde `main` en cuanto se fusiona su
pull request; el servidor MCP se actualiza solo a la última versión de GitHub cada vez que arranca
([MCP](MCP#siempre-la-última-versión)).

## Cuenta compartida

Con `init(shared=True)`, o sin proyecto en una herramienta de MonitorEO (el campo de proyecto vacío en QGIS y en el
asistente, `mo_init("")` en R, la línea de comandos sin `--project` ni `EE_PROJECT`, el servidor MCP), las
herramientas calculan con la cuenta de servicio `monitoreo-public` del proyecto
`ee-ugr-default-project`. Su token, de una hora y solo para Earth Engine, lo da el intermediario de `broker/`
(`main.py`, solo con la biblioteca estándar de Python), desplegado en Cloud Run en
https://monitoreo-broker-872770286973.europe-west1.run.app (`GET /token`; su dirección está en `services.BROKER`, y
`MONITOREO_BROKER` la cambia). El paquete pide otro token cuando caduca y no deja exportar a Google Drive con esta
cuenta.

La cuenta compartida es solo para las herramientas de MonitorEO
([condiciones de uso](Conceptos#condiciones-de-uso-de-la-cuenta-compartida)). Cada una se nombra con
`services.set_app(...)` (`qgis`, `cli`, `mcp`, `assistant`, `r`; `python` es el paquete solo, con `init(shared=True)`;
la app de campo manda `campo`), y solo entonces `init()` sin proyecto usa la cuenta compartida: el paquete solo pide un
proyecto (`services.NO_PROJECT`), para que una aplicación hecha con él no la use sin saberlo. `services._broker` manda
el nombre y la versión del paquete en cada petición (`?app=...&version=...`). En el intermediario:

- `REQUIRE_APP=1` (0 por defecto, hasta que queden pocas versiones anteriores a la v0.3.103, el paquete 0.3.113 y
  MonitorEO Campo 0.5.4) no da tokens ni respuestas a las peticiones sin herramienta (400, `code: app`);
- `BLOCKED` (direcciones, identificadores de usuario o herramientas separados por comas) no da nada a las que nombra
  (403, `code: blocked`);
- `/chat` solo responde a los asistentes de MonitorEO (`ASSISTANTS`), desde la herramienta `assistant`, desde `campo`
  o desde una versión que no dice su herramienta. Los del paquete empiezan sus instrucciones por `ASSISTANT` («You are
  the assistant of MonitorEO»), y los de la app de campo por `CAMPO` («Eres el asistente de MonitorEO Campo»). El modelo
  solo recibe las herramientas de ese asistente (`ASSISTANT_TOOLS` o `CAMPO_TOOLS`); las demás se quitan y sus nombres
  van al registro (`dropped_tools=`), y sin ninguna la respuesta es 403, `code: scope`. La única petición sin
  herramientas es la prueba del modelo en los ajustes de la app de campo (`CAMPO_TEST`). Una herramienta nueva de un
  asistente va también en su lista (`tests/test_offline.py` comprueba las dos), y el intermediario se despliega con la
  versión que la trae;
- `CHAT_DAY` (4000 por defecto, 1000 antes del 10 de diciembre de 2026; como mucho 78 al día en noviembre de 2026) limita las peticiones de `/chat` de todos
  juntos al día (429, `code: all`), sean cuales sean sus identificadores. Cada instancia de Cloud Run cuenta las suyas
  desde el inicio del día (UTC) o de la instancia, y hay 2 como mucho, así que es un límite del coste, no una cuenta
  exacta;
- `/usage` da `project_other_hours`: lo calculado por el proyecto sin el identificador de un usuario (la app de Earth
  Engine, el equipo, o alguien con un token fuera de las herramientas), para vigilarlo.

Se cambian al desplegar: `REQUIRE_APP=1 BLOCKED=203.0.113.7 broker/deploy.sh ee-ugr-default-project`. A diferencia de
los demás, `deploy.sh` los mantiene del intermediario desplegado cuando no se dan, para que un despliegue de otra
persona no acabe con un bloqueo; `REQUIRE_APP=0` y `BLOCKED=` (vacío) los deshacen. Quien copie a propósito el nombre de una herramienta y las instrucciones del asistente puede seguir usándolos: con un
código abierto y sin cuentas de usuario, estas medidas evitan el uso por defecto o por descuido, no el deliberado, que
`BLOCKED` corta cuando se ve.

No hay ninguna clave que pueda filtrarse: el servicio se ejecuta como `monitoreo-broker`, que solo puede crear tokens
de `monitoreo-public`, y esta tiene el rol `monitoreoCompute`, que solo calcula (valores, píxeles, mapas, miniaturas y
tablas del catálogo público de Earth Engine): no lee los assets del proyecto ni sus tareas, ni exporta. Por eso no se
usa el rol `earthengine.viewer`, que dejaría a cualquiera con un token leer los assets del proyecto. El contenedor lo
compila `monitoreo-build` (rol `run.builder`). Cada dirección puede pedir `LIMIT` tokens por hora (240 por defecto, 60 antes del 10 de diciembre de 2026: los participantes de un taller salen todos por la misma dirección); la cuota de Earth Engine
es la del proyecto, compartida con la app.

Cada usuario de la cuenta compartida tiene sus **research EECUs**: `USER_LIMIT` EECU-h al mes (100 por defecto, 25 antes del 10 de diciembre de 2026), para
que nadie gaste la cuota del proyecto, que es de todos. El usuario es el identificador anónimo de cada instalación
(`services.user_id()`: `mo-` y 16 cifras hexadecimales al azar, en `~/.config/monitoreo/user_id`), que el paquete
manda al pedir el token (`/token?user=`) y pone como *workload tag* de Earth Engine en todo lo que calcula. El
intermediario (`monitoreo-broker`, con el rol Monitoring Viewer del proyecto) lee la métrica «Completed EECU-seconds»
de Cloud Monitoring agrupada por *workload tag* desde el día 1 del mes (una consulta para todos, cada 5 minutos) y no
da tokens a quien ha gastado los suyos hasta el mes siguiente (403 con `code: spent`; el token que ya tiene dura como
mucho una hora más). `GET /usage?user=` dice lo gastado por el usuario y por el proyecto. Sin identificador (las
versiones anteriores a la 0.3.21) no hay token, salvo con `REQUIRE_USER=0`; si Cloud Monitoring no responde, se dan
tokens. Se cambian al desplegar: `USER_LIMIT=20 broker/deploy.sh ee-ugr-default-project`. El límite se basa en la buena
fe: quien borre el fichero del identificador empieza con uno nuevo (el interruptor de abajo sigue ahí).

Earth Engine cuenta la cuota mensual de un proyecto en los contadores de cuota de Cloud Monitoring, no en los cálculos
completados: `serviceruntime.googleapis.com/quota/allocation/usage` y `serviceruntime.googleapis.com/quota/limit`,
recurso `consumer_quota`, `quota_metric` `earthengine.googleapis.com/monthly_eecu_usage_time`. Ese contador incluye
también los cálculos en curso o que fallaron y baja cuando Earth Engine los ajusta; llegó al límite (3.600.000
EECU-segundos, 1000 EECU-h) de `ee-ugr-default-project` el 2026-11-17 a las 19:48 UTC, lo que lo puso en modo
restringido, cuando los cálculos completados eran un 45 % de él. `quota_seconds` (en el intermediario) lee el punto más reciente de cada uno en las últimas 50 horas de este mes (el límite se escribe más o menos
una vez al día y el uso cada 15 minutos mientras cambia; nunca el contador del mes anterior), y da `None` sin ellos o cuando el límite es
el máximo de int64 (sin límite mensual). Leerlos solo necesita `monitoring.timeSeries.list` (rol Monitoring Viewer),
como antes. En el intermediario, `/usage` toma `project_limit_hours` de `quota/limit` (`EECU_LIMIT`, 100.000 por defecto, el del nivel Partner del proyecto,
solo si no se puede leer), escala a él `project_reserve_hours` y da `project_left_hours` a partir de los cálculos
completados (como antes); añade `quota_reached` (lo contado ≥ 99,5 % del límite), `project_quota_used_hours`,
`project_quota_limit_hours`, `project_quota_percent` y `project_quota_time` (UTC), y `restricted` es también `true`
con `quota_reached`. Los research EECUs de cada usuario siguen siendo sus cálculos completados (el contador no es por
usuario), y los tokens solo se niegan por los cálculos completados, no por el contador, que puede bajar al día
siguiente.

Con su cuenta, `services.own_projects(known=())` lista los proyectos de Google Cloud de la cuenta de `earthengine
authenticate` registrados en Earth Engine (`{account, projects: [{project, name, registration}], register}`), para la
lista del asistente (`/api/projects`), **Projects…** de QGIS, `monitoreo projects`, la herramienta `own_projects` del
MCP y `mo_projects()` de R. El cliente OAuth de Earth Engine no tiene la API Resource Manager, así que no puede listar
todos los proyectos del usuario: los candidatos son `known`, `EE_PROJECT`, el proyecto de `earthengine set_project` (en
las credenciales), los de la CLI de Google Cloud (`_gcloud_projects`, de sus ficheros, sin ejecutarla), `ee-<usuario>`
(del correo de la cuenta) y los de BigQuery; cuando uno ya encontrado responde a la API Resource Manager, todos los de
la cuenta. De cada candidato (como mucho `PROJECTS_MAX`, 60) se pregunta a Earth Engine (`projects/{project}/config`,
su `registrationState`: no se calcula nada), y solo se dan los registrados. Pruebas: `tests/test_offline.py`, `tests/test_assistant.py`,
`tests/test_restricted_mode.py`.

- **Desplegar o actualizar**: `broker/deploy.sh ee-ugr-default-project` con `gcloud` iniciado con una cuenta
  propietaria del proyecto (everest@go.ugr.es). Se puede repetir: crea lo que falta y despliega una revisión nueva.
  Solo desde `main` tal como lo tiene GitHub, tras la fusión de su pull request (`git switch main && git pull`), sin
  nada sin confirmar en `broker/`: el intermediario es uno para todos, y una rama atrasada quitaría lo que han añadido
  los demás. `deploy.sh` se niega si no; `ALLOW_ANY=1` se salta esa comprobación, solo para un proyecto de prueba.
- **Pararla al momento** (los tokens ya dados dejan de valer):
  `gcloud iam service-accounts disable monitoreo-public@ee-ugr-default-project.iam.gserviceaccount.com --project ee-ugr-default-project`,
  y `enable` para volver a abrirla.
- **Uso**: los registros de Cloud Run (`monitoreo-broker`, región europe-west1) y la cuota de Earth Engine del
  proyecto en la consola de Google Cloud.

## App de Earth Engine y visor de resultados

- La app se genera con `gee/build.py` y se publica desde el Code Editor: ver
  [App de Earth Engine](App-de-Earth-Engine#para-los-administradores).
- El visor es una carpeta estática que escribe `monitoreo publish`: ver
  [Visor de resultados](Visor-de-resultados#mantenimiento).

## App de campo

MonitorEO Campo (`campo/`) es una página web (`campo/app/src/main/assets/www`: `app.js`, `ai.js`, `index.html`) dentro
de una app nativa mínima: `MainActivity.java` y `Net.java` en Android, y `ios/Campo/*.swift` en iPhone. Calcula con
`gee/core.js` y `gee/catalog.js` **sin cambios**, copiados en `www/lib/`. `campo/INTEGRACION.md` describe la
arquitectura, el puente con el código nativo y el asistente.

**Siempre con el núcleo de este repositorio.** La copia de `www/lib/` tiene que ser la de `gee/`:

- `gee/build.py` la copia cada vez que escribe la app de Earth Engine;
- `python campo/sync.py core` la copia a mano, tras cambiar `gee/core.js`;
- la compilación de Android también la copia antes de compilar (tarea `monitoreoCore` de `campo/app/build.gradle`);
- `tests/test_campo.py` falla si la copia no es la de `gee/`, o si `core.js` deja de tener una función que la app usa
  (`mo.<nombre>` en `app.js` y `ai.js`). Renombrar o quitar una de esas funciones exige cambiar la app en la misma PR.

**Se desarrolla aquí.** Desde el 2026-12-03 la app se desarrolla en este repositorio, en `campo/`, como las demás
herramientas: una rama desde `origin/main`, sus pruebas, su entrada `**Field app**` en el changelog y una PR. Así, un
cambio del núcleo que los usuarios ven en un resultado (un aviso nuevo, un campo de la respuesta) llega a las pantallas
de la app (`app.js`) y a su asistente (`ai.js`) en la misma PR. Un cambio de la app sube su versión (`versionName` y
`versionCode` de `campo/app/build.gradle`): su aviso de versión nueva la compara con el APK de la última release.

Hasta entonces se desarrollaba en su propio repositorio, `kampax/monitoreo-campo` (privado), del que `campo/` era un
subárbol de git; ahora no vuelve nada a él. Sus últimos cambios que aún no estén aquí entran una vez, antes de
archivarlo, en una rama del cambio y sin cambios pendientes (lo hace alguien con acceso a él):

```bash
git switch -c campo-ultimos-cambios origin/main
python campo/sync.py pull            # trae sus últimos commits a campo/ y copia el núcleo de gee/
```

`python campo/preparar.py` también copia el núcleo de `gee/` a la app, y `--check` dice si lo tiene.

**Compilar.**

- Android: JDK 17 y el SDK de Android (compileSdk 35). `cd campo && ./gradlew assembleRelease` deja el APK en
  `campo/app/build/outputs/apk/release/`.
- iPhone: solo en un Mac, con XcodeGen (`campo/ios/project.yml`).

En el simulador de iPhone (Xcode y `brew install xcodegen`), con un simulador abierto (`open -a Simulator`), y con la
versión de `campo/app/build.gradle`, como el workflow:

```bash
cd campo
(cd ios && xcodegen generate)
V=$(sed -n "s/.*versionName '\(.*\)'.*/\1/p" app/build.gradle); C=$(sed -n 's/.*versionCode \([0-9]*\).*/\1/p' app/build.gradle)
xcodebuild -project ios/Campo.xcodeproj -scheme Campo -configuration Debug -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' -derivedDataPath build MARKETING_VERSION=$V CURRENT_PROJECT_VERSION=$C build
xcrun simctl install booted build/Build/Products/Debug-iphonesimulator/Campo.app
xcrun simctl launch booted es.ugr.monitoreo.campo
```

La app usa el ciclo de vida de escenas de UIKit (`SceneDelegate` en `campo/ios/Campo/AppDelegate.swift` y
`UIApplicationSceneManifest` en `campo/ios/Info.plist`): compilada con el SDK de iOS 27, una app sin escenas se cierra
al abrirse. En iOS, `style.css` da 16 px a los campos (con menos, iOS amplía la página al escribir y no vuelve) y quita
el aspecto nativo a los de fecha (iOS los dibuja más anchos que media pantalla y se solapan).

El workflow `.github/workflows/campo.yml` (**Field app**) compila los dos:

- en cada push a `main` que cambie `campo/`, `gee/core.js` o `gee/catalog.js`, como artefactos (el `.ipa`, solo si cambia
  `campo/ios/` o el propio workflow: el resto de la app se copia en él tal cual);
- con cada tag `v*`, adjuntos a la versión (`MonitorEO-Campo-<versión>.apk` y `.ipa`).

El `.ipa` necesita un Mac de GitHub (un *runner* de macOS), y cuando hay mucha demanda no queda ninguno libre: GitHub
cancela el job `ios` tras unos 15 minutos en cola, sin ejecutar ningún paso, y la ejecución aparece como fallida aunque
el código esté bien. El workflow `.github/workflows/campo-retry-ios.yml` (**Field app, retry**), que arranca con cada
etiqueta, lo vigila casi 6 horas y vuelve a lanzar la compilación de la última etiqueta, hasta 24 intentos en total. Si
se agotan, o para otra ejecución, abre la ejecución en *Actions* y pulsa *Re-run failed jobs*. Una compilación que sí
empezó y falló es un error que hay que corregir, y no se repite.

El APK se firma con la clave de los secretos `CAMPO_KEYSTORE` (el keystore en base64), `CAMPO_KEYSTORE_PASSWORD`,
`CAMPO_KEY_ALIAS` y `CAMPO_KEY_PASSWORD`. Sin ellos se firma con una clave de depuración, solo para pruebas: Android
no instala un APK encima de otro firmado con otra clave. El `.ipa` va sin firma.

**Versión.** `versionName` y `versionCode` de `campo/app/build.gradle`; el `.ipa` lleva la misma.

## Licencia

Copyright (C) 2026 OBSNEV, Universidad de Granada.

[GNU General Public License v3.0 o posterior](https://www.gnu.org/licenses/gpl-3.0.html) (GPL-3.0-or-later; texto
completo en [`LICENSE`](https://github.com/monitoreo-obsnev/monitoreo/blob/main/LICENSE)): se puede usar, copiar,
modificar y redistribuir, también con fines comerciales, manteniendo los avisos de autoría (MonitorEO, OBSNEV,
Universidad de Granada) y distribuyendo las versiones modificadas con la misma licencia y su código fuente. Es la
licencia de los plugins de QGIS (QGIS es GPL v2 o posterior) y admite las librerías con licencia Apache 2.0 que lleva
el plugin (earthengine-api y las de Google). Los datos y mapas del visor de resultados tienen su propia licencia
([CC BY 4.0](Visor-de-resultados) por defecto).
