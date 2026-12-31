*[English version](English)*

<p align="center"><img src="images/monitoreo_obsnev.png" alt="Observatorio de Cambio Global de Sierra Nevada, Universidad de Granada, Ministerio de Ciencia, Innovación y Universidades, Cofinanciado por la Unión Europea, Agencia Estatal de Investigación y Junta de Andalucía" width="850"></p>

<img src="images/monitoreo_logo.png" width="120" align="right" alt="Logo de MonitorEO">

**MonitorEO-OBSNEV** es una herramienta abierta de monitorización de Variables Esenciales de la Biodiversidad basada
en sensores satelitales y modelos generados por la Universidad de Granada. Permite a la ciudadanía, gestores y
científicos crear mapas y gráficos de métricas clave de los ecosistemas para apoyar la toma de decisiones.

Esta wiki es el manual de las herramientas de MonitorEO: la **app de Earth Engine**, **QGIS**, **Python**, **R** y
**modelos de lenguaje** (MCP), con ejemplos paso a paso.

## ¿Qué herramienta uso?

| Quiero... | Herramienta | Manual |
|---|---|---|
| Publicar resultados para que los vea cualquiera, sin cuenta | Visor de resultados (administradores) | [Visor de resultados](Visor-de-resultados) |
| Pedir cálculos en lenguaje natural sin Claude, con un modelo abierto en mi ordenador, y reunirlos en un informe en PDF, sin interpretación | Asistente de IA (usa el servidor MCP) | [Asistente](Asistente) |
| Ver mapas, series y tendencias en el navegador, sin instalar nada ni tener cuenta de Earth Engine | [App de Earth Engine](https://ee-ugr-default-project.projects.earthengine.app/view/monitoreo) | [App de Earth Engine](App-de-Earth-Engine) |
| Hacer mapas, series y tendencias sin programar, junto a mis capas | Plugin de QGIS | [QGIS](QGIS) |
| Calcular las variables en puntos durante el trabajo de campo, con el GPS, y ver los resultados sin cobertura | App de campo MonitorEO Campo (Android e iPhone) | [App de campo](App-de-campo) |
| Trabajar en R con `sf`, `terra`, `ggplot2` o `rgee` | Paquete de R | [R](R) |
| Automatizar análisis en scripts o cuadernos | Paquete de Python | [Python](Python) |
| Lanzar cálculos desde la terminal | Línea de comandos (viene con el paquete de Python) | [Línea de comandos](Línea-de-comandos) |
| Preguntar en lenguaje natural ("¿ha cambiado el NDVI de Doñana en verano?") | Servidor MCP, con Claude u otro modelo | [MCP](MCP) |

Todas usan **las mismas funciones** del paquete de Python `monitoreo` (la app de Earth Engine, su traducción a
JavaScript): el mismo cálculo da el mismo resultado en todas. Todo se calcula en
[Google Earth Engine](https://earthengine.google.com) con la cuenta de cada usuario (la app, con la de MonitorEO), sin
servidor propio ni coste para el uso no comercial.

**Novedades.** Lo que trae cada versión está en el [registro de cambios](https://github.com/monitoreo-obsnev/monitoreo#changelog) (en inglés), al final del README.

## ¿Por dónde empiezo?

1. Para probar sin instalar nada: la [app de Earth Engine](https://ee-ugr-default-project.projects.earthengine.app/view/monitoreo).
2. Instala la herramienta que vayas a usar (el manual de cada una empieza por su instalación):
   - [Asistente de IA](Asistente#instalación): con su instalador.
   - [QGIS](QGIS#instalación): un zip, sin Python ni terminal.
   - [App de campo](App-de-campo#instalar): en el móvil, Android o iPhone ([descargar el APK de la última versión](https://github.com/monitoreo-obsnev/monitoreo/releases/latest)).
   - [R](R#instalación) y [Python](Python#instalación) (también para la línea de comandos): en el manual de cada uno.
   - [MCP](MCP#instalación), para usar MonitorEO con Claude; si nunca has usado una terminal, con su
     [instalación paso a paso](MCP#instalación-paso-a-paso-sin-saber-programar).
   - Sin más, MonitorEO calcula con su cuenta compartida; si quieres usar la tuya:
     [Cuenta de Earth Engine](Cuenta-de-Earth-Engine).
3. [Conceptos](Conceptos): variables, regiones, periodos, métricas, filtros, tendencias y comparaciones. Es común a
   todas las herramientas.
4. El manual de tu herramienta: [App de Earth Engine](App-de-Earth-Engine), [QGIS](QGIS), [MCP](MCP) (y el
   [asistente de IA](Asistente)), [Python](Python) (y [Línea de comandos](Línea-de-comandos)) o [R](R).
5. Si algo falla: [Problemas frecuentes](Problemas-frecuentes).

El código está en el [repositorio](https://github.com/monitoreo-obsnev/monitoreo) (cómo está organizado y cómo se
prueba y se publica: [Desarrollo](Desarrollo)); las dudas y errores, en sus
[issues](https://github.com/monitoreo-obsnev/monitoreo/issues).

## ¿Qué se puede hacer?

Sobre un área protegida, una ecorregión, un bioma (entero o su parte en otra región, p. ej. un país), un rectángulo, un
punto o tus propias capas, con las variables de satélite
del catálogo de MonitorEO (NDVI, EVI, LAI, CLre, CLreB7, WAVI, MSAVI2, NDWI, LSWI, MSI, NDSI, clorofila, temperatura de superficie,
evapotranspiración, producción primaria, fecha de quema, índices de sequía, albedo, aerosoles...) de Sentinel-2, Landsat y MODIS:

| | |
|---|---|
| **Series temporales**: un valor por día, 16 días, mes o año, en tabla, CSV y gráfica.<br><img src="images/ndvi_sierra_nevada.png" width="420" alt="Serie mensual del NDVI de Sentinel-2 en el Parque Nacional de Sierra Nevada, 2022-2023"> | **Mapas** de la variable resumida en el tiempo, como teselas o GeoTIFF con valores.<br><img src="images/ndvi_verano_2023.png" width="420" alt="Mediana del NDVI de Sentinel-2 del verano de 2023 en el Parque Nacional de Sierra Nevada"> |
| **Tendencias estacionales** (Mann-Kendall y pendiente de Sen) de cada mes, 16 días o año.<br><img src="images/tendencias_ndvi.png" width="420" alt="Tendencias mensuales del NDVI de MODIS de 2005 a 2024 en el Parque Nacional de Sierra Nevada"> | **Comparación de dos periodos**, en gráfica y en mapa de diferencias.<br><img src="images/comparacion_ndvi.png" width="420" alt="NDVI mensual de MODIS en 2005-2009 y en 2020-2024 en el Parque Nacional de Sierra Nevada"> |

Y además, por ejemplo:

- 🔥 **Incendios**: la severidad (dNBR con las clases del USGS, RBR o RdNBR con las de Miller y Thode, 2007, también
  con MODIS) y el perímetro de la superficie quemada. *¿Cuánto ardió en el incendio de Lanjarón de 2005, y con qué
  severidad?* ([Severidad de incendios](Conceptos#severidad-de-incendios-dnbr))
- 🌱 **Recuperación tras una perturbación**: cuánto tarda la vegetación en volver a su estado anterior, comparada con
  un anillo de control alrededor. *¿Se ha recuperado ya el NDVI del área quemada?*
  ([Recuperación](Conceptos#recuperación-tras-una-perturbación))
- 📉 **Anomalías**: cuánto se aparta cada mes o año de lo normal. *¿Fue el verano de 2022 anormalmente seco en
  Doñana?* ([Anomalías estandarizadas](Conceptos#anomalías-estandarizadas))
- 🎞️ **Animaciones** (GIF o MP4) de una variable año a año o mes a mes.
  ([Animaciones](Conceptos#animaciones-timelapses))
- 🗺️ **Estadísticas por polígono** de un mapa, y **descargas de GeoTIFF** (una variable, o una receta de varias en
  rejillas alineadas, para modelos). Con tu cuenta, **exportaciones** de mapas y series grandes a Google Drive.
- ⛰️ **Relieve, clima, ecorregiones y biomas** (RESOLVE 2017): sus mapas con la leyenda de sus clases, la superficie
  de cada clase, una variable en cada ecorregión o bioma, o solo los píxeles de algunos. *¿Qué superficie de cada bioma
  hay en España?* ([Ecorregiones y biomas](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas))
- 🛰️ **Cualquier imagen o colección de Earth Engine indicada por su ID**, no solo las variables del catálogo: del
  catálogo de datos de Earth Engine o del **catálogo de la comunidad de GEE**, que todas las herramientas listan por
  temas. *¿Qué datos de población hay en el catálogo de la comunidad?*
  ([Datos de Earth Engine por su ID](Conceptos#datos-de-earth-engine-por-su-id))

## Aviso

Tanto los datos de entrada (imágenes de satélite, modelos y mapas) como los algoritmos de MonitorEO están sujetos a
errores y en continua revisión, por lo que los resultados pueden cambiar de una versión a otra. Los tests estadísticos
pueden dar falsos positivos (un cambio que no es real) y falsos negativos (un cambio real que no se detecta).
Contrasta los resultados con datos de campo u otras fuentes independientes antes de tomar decisiones con ellos.

Más en [Limitaciones y errores](Conceptos#limitaciones-y-errores).

## ¿Cómo se cita?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23814894.svg)](https://doi.org/10.5281/zenodo.23814894)

Si usas MonitorEO en un trabajo, cítalo con su DOI de Zenodo, que lleva siempre a la última versión:

> Observatorio de Cambio Global de Sierra Nevada (2026). *MonitorEO* [Software]. Zenodo.
> https://doi.org/10.5281/zenodo.23814894

Cada versión tiene además su propio DOI, en su página de [Zenodo](https://doi.org/10.5281/zenodo.23814894), para
citar exactamente la que usaste. El [repositorio](https://github.com/monitoreo-obsnev/monitoreo) da la cita en APA y
BibTeX en «Cite this repository». Las herramientas dan la misma cita: `monitoreo about`, la herramienta `about` del
servidor MCP, `mo_about()` y `citation("monitoreo")` en R, «About MonitorEO» en el plugin de QGIS y en la app de
Earth Engine, y el pie del visor de resultados. Los informes del [visor de resultados](Visor-de-resultados) se citan aparte: cada
uno dice cómo.

MonitorEO calcula con Google Earth Engine: cítalo también,

> Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth Engine:
> Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment*, 202, 18–27.
> https://doi.org/10.1016/j.rse.2017.06.031

y las referencias de cada resultado (las de sus variables, conjuntos de datos de Earth Engine y métodos, con sus DOI),
que todas las herramientas dan con él: ver [Referencias de los resultados](Conceptos#referencias-de-los-resultados).

## Agradecimientos

MonitorEO es un resultado del Proyecto EVEREST (PID2023-151939OB-I00), financiado por MICIU/AEI
10.13039/501100011033 y cofinanciado por FEDER – Unión Europea, y del Proyecto NevadEO (C-EXP-074-UGR23),
cofinanciado por el Programa FEDER 2014-2020 y la Consejería de Economía, Conocimiento, Empresa y Universidades de la
Junta de Andalucía. Es también un resultado del Proyecto PRESINMED (Preserving the singularity of Mediterranean
high-mountain biodiversity hotspots: a NBS approach, PCI 2025-163175) de la convocatoria Biodiversa+ NBS 2023.

Los logotipos de las entidades financiadoras están al pie de cada página.

## Licencia

Copyright (C) 2026 OBSNEV, Universidad de Granada.
[GNU General Public License v3.0 o posterior](https://github.com/monitoreo-obsnev/monitoreo/blob/main/LICENSE): se
puede usar, modificar y redistribuir, también con fines comerciales, manteniendo los avisos de autoría y con la misma
licencia (detalles en [Desarrollo](Desarrollo#licencia)).
