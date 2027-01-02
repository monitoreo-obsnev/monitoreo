*[English version](Field-app)*

# App de campo: MonitorEO Campo para Android e iPhone

MonitorEO Campo es la app de MonitorEO para el trabajo de campo. Guardas puntos (por GPS, tocando el mapa, por
coordenadas o importados) y calculas en cada uno las variables de MonitorEO: el valor del periodo, la serie temporal,
la tendencia y la capa alrededor del punto. Calcula en Google Earth Engine **con el mismo código que la
[app de Earth Engine](App-de-Earth-Engine)** (`gee/core.js` y `gee/catalog.js`, sin cambios), así que da los mismos
resultados que las demás herramientas. Los resultados quedan guardados en el teléfono y se ven sin cobertura.

Está en español y en inglés: el botón **EN/ES** de la cabecera cambia el idioma (por defecto, el del teléfono) y se
conservan los puntos, los resultados y los ajustes. El asistente responde en el idioma elegido.

Tiene modo oscuro (desde la 0.5.1): **Ajustes → Apariencia → Tema** es **Automático (el del teléfono)**, por defecto,
que sigue al teléfono y cambia cuando él cambia, o **Claro** u **Oscuro**, diga lo que diga el teléfono. La página, los
controles del mapa, los gráficos y las barras del sistema toman sus colores; el mapa base no cambia.

## Instalar

**[Descargar la última versión](https://github.com/monitoreo-obsnev/monitoreo/releases/latest)** (la página de la última versión de MonitorEO en GitHub).

En esa página, abajo, en **Assets**, toca `MonitorEO-Campo-<versión>.apk` (Android) o `MonitorEO-Campo-<versión>.ipa`
(iPhone), por ejemplo `MonitorEO-Campo-0.5.5.apk`. El enlace lleva siempre a la última versión; las anteriores están
en [todas las versiones](https://github.com/monitoreo-obsnev/monitoreo/releases). Los demás archivos de esa página
(`monitoreo_qgis-…zip`, `asistente-monitoreo-…zip`) son de otras herramientas.

### Android (8.0 o posterior)

1. En el teléfono, abre [la última versión](https://github.com/monitoreo-obsnev/monitoreo/releases/latest) y descarga el `.apk` de **Assets**, o descárgalo en el ordenador y
   cópialo al teléfono por cable, Drive o Telegram. Ábrelo.
2. Android pedirá permitir **instalar apps desconocidas** para la app desde la que lo abres (el navegador, Archivos…).
3. Para actualizar, instala el APK nuevo encima: los puntos y los resultados se conservan.

Con el cable y la depuración USB activada también se puede instalar desde el ordenador:
`adb install -r MonitorEO-Campo-<versión>.apk`.

### iPhone

**De momento, la versión para iPhone solo se instala desde un ordenador, con [Sideloadly](https://sideloadly.io) o
[AltStore](https://altstore.io), y sirve para pruebas.** No está en la App Store ni en TestFlight. El `.ipa` no lleva
firma: esas herramientas lo firman con tu Apple ID al instalarlo. Abrir el `.ipa` en el propio iPhone no lo instala.

Con Sideloadly, desde Windows o Mac:

1. En Windows, instala iTunes (de apple.com, no de la Microsoft Store). Después instala [Sideloadly](https://sideloadly.io).
2. Conecta el iPhone por cable, arrastra el `.ipa` a Sideloadly, escribe tu Apple ID y pulsa **Start**.
3. En el iPhone, ve a **Ajustes › General › VPN y gestión de dispositivos** y confía en tu Apple ID.
4. En **Ajustes › Privacidad y seguridad**, activa el **Modo de desarrollador** y reinicia el teléfono.

Con AltStore los pasos son parecidos. Instala AltServer en el ordenador y AltStore en el iPhone, y abre el `.ipa` desde
AltStore. AltStore renueva la firma solo, por Wi-Fi, si el ordenador está encendido con AltServer.

Lo que hay que saber:

- **Caduca a los 7 días.** Con un Apple ID gratuito, la firma dura 7 días y después la app no abre. Reinstálala igual
  (o deja que AltStore la renueve): los puntos y los resultados se conservan.
- **Como mucho 3 apps.** Un Apple ID gratuito tiene como máximo 3 apps instaladas así a la vez.
- **Un Apple ID secundario.** Sideloadly y AltStore no son de Apple, y les das tu Apple ID: mejor usar uno secundario,
  no el principal.
- **Con un Mac y Xcode** también se instala desde el código (`campo/ios`, ver [Desarrollo](Desarrollo#app-de-campo)),
  con la misma caducidad de 7 días.

Para que dure un año, o para instalarla sin ordenador (TestFlight o App Store), hace falta la cuenta de desarrollador
de Apple (Apple Developer Program), que MonitorEO aún no tiene.

### Actualizar

Una vez al día, con conexión, la app comprueba si hay una versión nueva en GitHub y lo avisa. **Ajustes → Versiones**
muestra la versión instalada y, si hay otra más nueva, el botón **Descargar la versión nueva**. **Buscar versión nueva**
lo comprueba al momento. El aviso dice cómo instalarla:

- si el APK está firmado con la clave de la app, Android lo instala encima y se conservan los puntos y los resultados;
- si está firmado con una clave de prueba, antes hay que exportar los puntos (**Puntos → Exportar**), desinstalar la
  app e importar los puntos después; los resultados guardados se pierden;
- en el iPhone, se instala con Sideloadly o AltStore como la primera vez y se conservan los datos.

## Cuenta de Earth Engine

En **Ajustes → Cuenta de Earth Engine**:

- **Cuenta compartida de MonitorEO** (por defecto): gratis y sin configurar nada, con 100 h EECU al mes por instalación,
  como las demás herramientas sin proyecto (ver [Cuenta de Earth Engine](Cuenta-de-Earth-Engine)).
- **Mi cuenta de servicio**: copia al teléfono el JSON de una cuenta de servicio registrada en Earth Engine, pulsa
  **Elegir JSON de la cuenta de servicio** y borra después la copia de Descargas. La clave queda solo en el almacenamiento privado de la app (en
  el iPhone, en el llavero) y no se respalda. El proyecto es el `project_id` del JSON, salvo que escribas otro.

**Probar conexión** comprueba la cuenta.

## Uso en el campo

- **Antes de salir**, con wifi: añade los puntos y pulsa **Puntos → Precalcular ficha de todos los puntos**. Haz
  también las series o tendencias que quieras ver. Cada resultado queda guardado con su fecha.
- **En el campo**: ◎ en el mapa (o **+ Mi ubicación**) y después guardar o **Analizar**. Con cobertura se calcula al
  momento.
- **Análisis** de un punto:
  - **Ficha rápida**: NDVI, EVI, NDWI y NDSI de Sentinel-2 de los últimos 60 días, LST de Landsat de 90 días,
    precipitación de ERA5-Land del último año, elevación y pendiente. Quita el agua de la lista **Agua que se quita**
    (la marcada en cada imagen, el agua permanente del JRC o ninguna), como los demás análisis; con otra que la de
    cada imagen, es una ficha aparte, que lo dice.
  - **Valor del periodo**, **serie temporal** (mensual, 16 días o anual) y **tendencia anual** (Mann-Kendall, MK-AR1,
    Hamed-Rao o TFPW, con la p corregida si cada año depende del anterior y la tendencia [con la otra métrica](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año), la media o la mediana de cada año, con la pendiente de Sen y la temporada opcional; con 20 años o más, dice si la tendencia cambia dentro del periodo y su pendiente desde entonces), como en las demás herramientas (ver
    [Conceptos](Conceptos)).
  - **Capa en el mapa**: la variable en un círculo de 3 km, guardada como imagen. Se ve también sin cobertura, y su
    leyenda permite cambiar la opacidad u ocultarla.
  - Una variable de una sola métrica la muestra fija: los días con nieve de SCD, el día de fusión de SMOD, la
    media de SCF y CF, el mínimo de BURNDATE. El paso de SMOD, GPP y NPP es anual, fijo. Las fechas, la temporada y el paso se comprueban
    antes de conectar con Earth Engine, y **Cancelar el cálculo** deja de esperar un cálculo en curso: Earth Engine
    puede acabarlo, pero su resultado no se guarda.
  - Los avisos de lo elegido salen bajo el formulario antes de calcular (⚠) y se quedan con el resultado: los días del
    periodo sin datos (p. ej. BURNDATE de FireCCI51, ref 183, cuyas imágenes terminan en 2020: para incendios
    posteriores, MCD64A1, ref 182), un BURNDATE de varios años (el día del año de cada quema: su mínimo mezcla días de
    años distintos, así que un periodo dentro de un año, o una serie mensual o anual) u otra métrica pedida para una
    variable de una sola (se calcula con la suya).
- **Radio**: el píxel del punto o un círculo de 30 a 500 m. Si el píxel de la variable es mayor que el círculo (MODIS,
  clima), se usa el píxel del punto. Cada resultado dice con qué tamaño de píxel se calculó, qué datos usó y, con ?, la
  sección del manual de su variable. Debajo van sus avisos (⚠, en inglés, como en las demás herramientas): los días
  del periodo sin datos, o los valores de una variable de Landsat sin armonizar que vienen de Landsat 5 o 7 y de
  Landsat 8 o 9 (p. ej. el NDSI a lo largo de 2013: parte de un cambio puede venir del cambio de sensor, ver
  [Conceptos](Conceptos)). Los resultados guardados antes de la versión 0.5.2 de la app no los tienen.
- **Opciones de calidad** de MonitorEO: corrección topográfica SCS+C de la reflectancia de Landsat (Sentinel-2 ya viene
  corregido), nieve también por su NDSI ≥ 0,4 y **Agua que se quita**: la marcada en cada imagen (por defecto), el
  agua permanente del JRC Global Surface Water (tras un incendio: las marcas confunden la ceniza oscura con agua) o
  ninguna. No en las variables que miden agua, que la conservan. Para las variables de Landsat, **Armonizar Landsat 5
  y 7 con Landsat 8 y 9** (marcada por defecto) y **Landsat 7 después de 2003**: no, solo en el hueco entre Landsat 5 y
  8 (2011-11-18 a 2013-03-17), solo en los pasos con pocas imágenes (los que las demás ven en menos del 80 % de la
  región), o todas sus imágenes, con las franjas sin datos de su corrector de líneas de barrido (ver
  [Filtros por píxel](Conceptos#filtros-por-píxel)).
- **Mapas sin conexión**: ⤓ en el mapa. Encuadra la zona, elige el detalle máximo y el mapa base (satélite y/o
  topográfico). Antes de descargar dice el tamaño de la zona, las teselas y los MB aproximados. Las zonas descargadas se
  ven o se borran en **Ajustes → Mapas sin conexión**. Descarga solo lo que vayas a visitar (uso personal). Con la
  zona se puede descargar la [grilla de píxeles](#grilla-de-píxeles) de un sensor.
- **Puntos**: se importan y exportan en GeoJSON o CSV.

Sin cobertura no hay cálculos nuevos, porque Earth Engine está en la nube. Sí funcionan los puntos, el GPS, los
resultados y capas guardados y el mapa base de las zonas descargadas.

## Grilla de píxeles

Para muestrear en el centro de los píxeles de un sensor, la app dibuja sobre una zona la grilla real de sus píxeles:
Sentinel-2 de 10 m (por defecto) o de 20 m, Landsat de 30 m o MODIS de 250, 500 o 1000 m.

- **Descargarla**: ⤓ en el mapa, como un mapa sin conexión. Debajo de los mapas base, marca **Grilla de píxeles** y
  elige el sensor. La estimación dice cuántos píxeles tendrá; el máximo es 20 000 (acerca el mapa o elige un sensor de
  píxel más grande). Se puede descargar solo la grilla, sin mapas base, y entonces también sin conexión. Primero se
  calcula la grilla y después se descargan las teselas; si la grilla falla, las teselas siguen y el mensaje final dice
  por qué. La grilla se guarda con su zona.
- **En el mapa**: las celdas con líneas finas y sus centros, del mismo color pero más tenues: amarillo claro sobre el
  satélite y naranja oscuro sobre el topográfico. Con el mapa lejos solo se ve el contorno punteado de la zona; al
  acercarlo, las celdas, y después también los centros.
- **Tocar un píxel** abre el punto nuevo en el centro exacto de ese píxel (no en el punto tocado), con la línea
  «Centro del píxel de …» y el CRS. Fuera de la grilla, el mapa funciona como siempre.
- **El recuadro de la grilla**, arriba a la izquierda, tiene la opacidad (se recuerda) y el botón **Quitar**, que la
  saca del mapa sin borrarla de la zona. Se vuelve a mostrar en **Ajustes → Mapas sin conexión** (botón **Grilla**;
  **Ver** encuadra la zona con su grilla). Se ve una grilla a la vez, y la app la recuerda al reabrirse.

### Cómo se calcula

Con conexión, en Earth Engine (Gorelick et al., 2017): `Geometry.coveringGrid` del rectángulo de la zona en la
proyección de una banda de la imagen más reciente del sensor en el centro de la zona (del último año, o de cualquier
fecha si no hay), es decir, la grilla de los propios datos: B4 o B11 de `COPERNICUS/S2_SR_HARMONIZED`, SR_B4 de
`LANDSAT/LC08/C02/T1_L2`, sur_refl_b01 de `MODIS/061/MOD09GQ`, sur_refl_b03 de `MODIS/061/MOD09GA` y LST_Day_1km de
`MODIS/061/MOD11A1`. El resumen dice «de Earth Engine».

Sin conexión, o si Earth Engine no responde, se calcula **en el teléfono** («calculada en el teléfono»), con las mismas
convenciones que da Earth Engine:

- **Sentinel-2** (L2A): UTM de la zona del centro, con los bordes de los píxeles en múltiplos de 10 o 20 m.
- **Landsat** (Colección 2, nivel 2): UTM, con los bordes a 15 m de los múltiplos de 30 m; en el hemisferio sur (EPSG:327zz),
  la y a 25 m, porque el USGS lo grilla en la zona norte con y negativa.
- **MODIS** (C6.1): proyección sinusoidal sobre la esfera de 6 371 007,181 m (SR-ORG:6974), con la grilla de sus
  teselas (Wolfe et al., 1998).

La UTM se calcula con las series de Krüger de 6.º orden (Karney, 2011). Antes de calcular, la app comprueba que sus
proyecciones reproducen valores de Earth Engine a menos de 1 cm, y que la zona está donde esta grilla es correcta: UTM
entre 80° S y 84° N, fuera de las excepciones de Noruega y Svalbard, sin cruzar el ecuador; MODIS a más de 5° de los
polos. Si algo falla no hay grilla, y la app dice por qué. Con conexión, la grilla de Earth Engine se compara con la del
teléfono (tres centros, a menos de 5 cm); si no coinciden, la lista de zonas lo dice. Las dos dan los mismos centros; el
número de celdas puede diferir en una o dos celdas del borde.

**Cerca del borde de una zona UTM** (a menos de 0,6° para Sentinel-2 o 1,6° para Landsat) la app avisa: algunas
imágenes de esa zona pueden venir en la zona UTM vecina, con otra grilla (en −6° de longitud, Sentinel-2 tiene teselas
en las zonas 29 y 30). Si la zona cruza el límite entre dos zonas UTM, se usa la de su centro.

Referencias:

- Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth Engine:
  Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment*, 202, 18–27.
  https://doi.org/10.1016/j.rse.2017.06.031
- Karney, C. F. F. (2011). Transverse Mercator with an accuracy of a few nanometers. *Journal of Geodesy*, 85, 475–485.
  https://doi.org/10.1007/s00190-011-0445-3
- Wolfe, R. E., Roy, D. P., & Vermote, E. (1998). MODIS land data storage, gridding, and compositing methodology:
  Level 2 grid. *IEEE Transactions on Geoscience and Remote Sensing*, 36(4), 1324–1338. https://doi.org/10.1109/36.701082

## Preguntar (asistente)

La pestaña **Preguntar** responde preguntas sobre tus puntos, como «¿el NDVI de verano está aumentando aquí desde
2017?». Usa los resultados guardados o calcula lo que haga falta con las mismas funciones que los botones de Análisis.
Antes de un cálculo largo pide confirmación, y cada resultado queda guardado con el punto. El punto de la cabecera es
un botón para elegir sobre qué punto preguntar: la ubicación actual, uno de los puntos guardados o uno nuevo, tocando
el mapa o escribiendo sus coordenadas.

En **Ajustes → Asistente (Preguntar)** se elige el modelo: el de MonitorEO (gratis, con un límite diario, como el
[asistente](Asistente)) o tu propia clave de Claude, Gemini o GLM. Necesita conexión.

A diferencia del asistente de escritorio, aquí el modelo **recibe los valores agregados** de cada resultado (la media
del punto, la serie, la tendencia con su p) y sus avisos, para poder explicarlos. Todo número sale de un cálculo, una
tendencia solo es significativa con p < 0,05 y cada respuesta termina con la fuente de los datos. Conoce las reglas de
BURNDATE (su única métrica, un periodo dentro de un año, FireCCI51 hasta 2020) y de Landsat (armonizado por defecto;
Landsat 7 después de 2003 solo si se pide o faltan imágenes), y puede pedir también Landsat 7 o quitar la armonización. La conversación y esos
valores van al proveedor del modelo elegido.

## Citar

Los resultados de la app se citan como los de MonitorEO y Google Earth Engine (ver [Inicio](Home#cómo-se-cita)), con las
referencias y créditos de los datos de cada variable.

## Sugerir un cambio o informar de un error

En **Ajustes**, al final, o con el botón ✉ de la cabecera: en GitHub o con el formulario anónimo, como en las demás
herramientas.

## Para desarrolladores

El código está en la carpeta `campo` del repositorio. Cómo se compila, se prueba y se sincroniza con su repositorio de
desarrollo: ver [Desarrollo](Desarrollo#app-de-campo).
