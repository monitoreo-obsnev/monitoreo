*[English version](QGIS-plugin-downloads)*

# Estadísticas de uso del plugin de QGIS

Cuántas veces se ha descargado el [plugin de QGIS](QGIS) de MonitorEO en
[plugins.qgis.org](https://plugins.qgis.org/plugins/monitoreo_qgis/), día a día, y cómo se compara con los plugins
publicados hace más o menos el mismo tiempo.

Las figuras de esta página se actualizan solas cada día: son las de la última ejecución de la acción
[Plugin stats](https://github.com/monitoreo-obsnev/monitoreo/actions/workflows/plugin-stats.yml) del repositorio, que
se ejecuta cada día a las 04:37 UTC. Las cifras del día (las descargas totales, las de cada versión, las nuevas por día
y el percentil en su cohorte) están en la tabla del
[README de la rama `plugin-stats`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/README.md), y su
historia en [`summary.csv`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/summary.csv) (una fila por
día) y [`versions.csv`](https://github.com/monitoreo-obsnev/monitoreo/blob/plugin-stats/versions.csv) (las descargas
de cada versión, cada día).

## MonitorEO entre los plugins de su edad

![MonitorEO entre los plugins de plugins.qgis.org](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/cohort.png)

Las bandas son las descargas de los plugins de cada edad, hoy: del 10 al 90 %, del 25 al 75 % y la mediana. El punto
rojo es MonitorEO, uno por día. El eje vertical es logarítmico.

## Descargas de cada versión

![Descargas de cada versión de MonitorEO](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/versions.png)

Las descargas de cada versión publicada, con la fecha en que se subió, y su mediana (la línea discontinua).

## Día a día

![Descargas nuevas y percentil, día a día](https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/plugin-stats/report/daily.png)

Arriba, las descargas nuevas de cada día y su media en los últimos 7 días (aparecen desde el segundo día de datos).
Abajo, el percentil de MonitorEO en su cohorte: entre todos los plugins y entre los del mismo tema.

## Cómo leerlas

- **Una descarga no es un usuario.** plugins.qgis.org cuenta cada instalación y cada actualización. Con una versión
  cada pocos días, los mismos usuarios vuelven a descargarlo, así que el total crece con el ritmo de las versiones. Las
  descargas de una versión (su mediana) son una cota superior aproximada de los usuarios activos mientras fue la
  última, y aún incluyen las del equipo y las de robots.
- **La cohorte** son los plugins (no obsoletos) publicados dentro de ±25 % de la edad de MonitorEO (al menos ±7 días).
  Su percentil dice qué parte de ellos tiene menos descargas. Los demás plugins no publican necesariamente tan a
  menudo, así que la comparación favorece a un plugin con muchas versiones.
- **Las bandas** de la primera figura son un corte transversal: los plugins de cada edad hoy, no el recorrido de un
  plugin. Las cohortes más antiguas vivieron otros tiempos (por ejemplo, antes de QGIS 4), así que son una referencia,
  no una previsión.
- **El mismo tema** son los plugins cuyo nombre o etiquetas hablan de Earth Engine, teledetección, NDVI, Sentinel,
  Landsat, MODIS o series temporales: un grupo pequeño, cuyo percentil se mueve mucho.

## De dónde salen

`.github/plugin_stats.py` lee cada día los catálogos `plugins.xml` de plugins.qgis.org (los de QGIS 3.40, 3.44 y 4.0)
y la página del plugin, y guarda en la rama `plugin-stats` el catálogo del día, las descargas de cada versión, el
resumen y estas figuras. Esa rama solo guarda estos ficheros y nunca se fusiona con `main`. No calcula nada en Earth
Engine.

Para ejecutarlo a mano: *Actions > Plugin stats > Run workflow*. Si las figuras dejan de cambiar, mira allí la última
ejecución. Las figuras pueden tardar unos minutos en verse nuevas, por la caché de GitHub y del navegador.
