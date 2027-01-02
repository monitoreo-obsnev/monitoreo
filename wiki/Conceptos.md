*[English version](Concepts)*

# Conceptos

Lo que comparten todas las herramientas: qué variables hay, cómo se indica la región y el periodo, cómo se resume
el tiempo y el espacio y qué filtros se aplican. Python, R, el servidor MCP y el plugin de QGIS usan los mismos
nombres de opción, así que esta página vale para las cuatro.

## Variables

Las del catálogo de MonitorEO, calculadas con Google Earth Engine. El complemento de QGIS y la app de Earth Engine las
agrupan por **temas**: primero el tema y después sus variables y sus análisis propios (la severidad de un incendio, en
**Fire**/Incendios).

| Tema | Variables |
|---|---|
| Vegetación (Vegetation) | [NDVI](#ndvi-índice-de-vegetación-de-diferencia-normalizada), [EVI](#evi-índice-de-vegetación-mejorado), [LAI](#lai-índice-de-área-foliar), [CLre](#clre-y-clreb7-índice-de-clorofila-del-borde-rojo), [CLreB7](#clre-y-clreb7-índice-de-clorofila-del-borde-rojo), [WAVI](#wavi-índice-de-vegetación-ajustado-al-agua), [MSAVI2](#msavi2-índice-de-vegetación-ajustado-al-suelo-modificado), [GPP](#gpp-y-npp-producción-primaria-bruta-y-neta), [NPP](#gpp-y-npp-producción-primaria-bruta-y-neta), [TCB](#tcb-tcg-y-tcw-tasseled-cap-de-landsat), [TCG](#tcb-tcg-y-tcw-tasseled-cap-de-landsat), [TCW](#tcb-tcg-y-tcw-tasseled-cap-de-landsat), [CANOPY_HEIGHT](#canopy_height-y-tree_cover-altura-del-dosel-y-cobertura-arbórea), [TREE_COVER](#canopy_height-y-tree_cover-altura-del-dosel-y-cobertura-arbórea) |
| Agua (Water) | [NDWI](#ndwi-índice-de-agua-de-diferencia-normalizada), [LSWI](#lswi-índice-de-agua-superficial-terrestre), [MSI](#msi-índice-de-estrés-hídrico), [Chl-a](#chl-a-clorofila-a-en-el-agua), [NDCI](#ndci-índice-de-clorofila-de-diferencia-normalizada) |
| Nieve (Snow) | [NDSI](#ndsi-índice-de-nieve-de-diferencia-normalizada), [SCF](#scf-frecuencia-de-nieve), [SCD](#scd-días-de-nieve), [SMOD](#smod-día-de-deshielo) |
| Incendios (Fire) | [NBR](#nbr-y-rbr-incendios), [RBR](#nbr-y-rbr-incendios), [RdNBR](#rdnbr-dnbr-relativo-incendios), [BURNDATE](#burndate-fecha-de-quema) y la severidad de un incendio |
| Energía y temperatura (Energy and temperature) | [LST](#lst-temperatura-de-la-superficie), [LST_NIGHT](#lst-temperatura-de-la-superficie), [ALBEDO](#albedo), [ET](#et-y-le-evapotranspiración-y-calor-latente), [LE](#et-y-le-evapotranspiración-y-calor-latente) |
| Atmósfera (Atmosphere) | [ARSL](#arsl-profundidad-óptica-de-aerosoles), [CF](#cf-frecuencia-de-nubes) |
| Clima (Climate) | [PRECIP](#clima-precipitación-temperatura-y-balance-de-agua), [TMEAN](#clima-precipitación-temperatura-y-balance-de-agua), [TMIN](#clima-precipitación-temperatura-y-balance-de-agua), [TMAX](#clima-precipitación-temperatura-y-balance-de-agua), [PET](#clima-precipitación-temperatura-y-balance-de-agua), [AET](#clima-precipitación-temperatura-y-balance-de-agua), [CWD](#clima-precipitación-temperatura-y-balance-de-agua), [SOILM](#clima-precipitación-temperatura-y-balance-de-agua), [VPD](#clima-precipitación-temperatura-y-balance-de-agua), [PDSI](#pdsi-y-spei-índices-de-sequía), [SPEI1](#pdsi-y-spei-índices-de-sequía), [SPEI3](#pdsi-y-spei-índices-de-sequía), [SPEI6](#pdsi-y-spei-índices-de-sequía), [SPEI12](#pdsi-y-spei-índices-de-sequía), [BIO01](#bio01-a-bio19-variables-bioclimáticas-de-worldclim) a [BIO19](#bio01-a-bio19-variables-bioclimáticas-de-worldclim) |
| Relieve (Terrain) | [ELEVATION](#elevation-y-slope-elevación-y-pendiente), [SLOPE](#elevation-y-slope-elevación-y-pendiente), [ASPECT](#aspect-orientación), [TWI](#twi-índice-topográfico-de-humedad) |
| Ecosistemas (Ecosystems) | [ECOREGION](#ecoregion-y-biome-ecorregiones-y-biomas), [BIOME](#ecoregion-y-biome-ecorregiones-y-biomas) (capas categóricas, de clases) |

En Python, la línea de órdenes, R y el servidor MCP, `list_variables` da el tema de cada variable y filtra por él
(`theme='climate'`, `--theme climate`, `mo_variables(theme = "climate")`).

Los menús tienen dos temas más, sin variables del catálogo: **Earth Engine data (by its ID)** (Datos de Earth Engine
por su ID), cualquier imagen o colección de imágenes de Earth Engine
([Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id)), y **GEE Community Catalog** (Catálogo de la
comunidad de GEE), los conjuntos de datos de ese catálogo por sus propios temas
([Catálogo de la comunidad de GEE](#catálogo-de-la-comunidad-de-gee)).

| Variable | Qué mide | Sensores (píxel) | Unidad |
|---|---|---|---|
| [`NDVI`](#ndvi-índice-de-vegetación-de-diferencia-normalizada) | Índice de vegetación de diferencia normalizada | Sentinel-2 (10 m), Landsat (30 m), MODIS Terra MOD13Q1 y Aqua MYD13Q1 (250 m) | – |
| [`EVI`](#evi-índice-de-vegetación-mejorado) | Índice de vegetación mejorado | Sentinel-2, Landsat, MODIS MOD13Q1 y MYD13Q1 | – |
| [`LAI`](#lai-índice-de-área-foliar) | Índice de área foliar | MODIS MCD15A3H (500 m) | – |
| [`CLre`](#clre-y-clreb7-índice-de-clorofila-del-borde-rojo) | Índice de clorofila del borde rojo (B8 / B5 − 1) | Sentinel-2 (20 m) | – |
| [`CLreB7`](#clre-y-clreb7-índice-de-clorofila-del-borde-rojo) | Índice de clorofila del borde rojo con B7 (B7 / B5 − 1) | Sentinel-2 (20 m) | – |
| [`WAVI`](#wavi-índice-de-vegetación-ajustado-al-agua) | Índice de vegetación ajustado al agua | Sentinel-2 (10 m) | – |
| [`MSAVI2`](#msavi2-índice-de-vegetación-ajustado-al-suelo-modificado) | Índice de vegetación ajustado al suelo modificado | Sentinel-2 (10 m), Landsat | – |
| [`TCB`](#tcb-tcg-y-tcw-tasseled-cap-de-landsat), [`TCG`](#tcb-tcg-y-tcw-tasseled-cap-de-landsat), [`TCW`](#tcb-tcg-y-tcw-tasseled-cap-de-landsat) | Brillo, verdor y humedad del Tasseled Cap | Landsat | – |
| [`GPP`](#gpp-y-npp-producción-primaria-bruta-y-neta), [`NPP`](#gpp-y-npp-producción-primaria-bruta-y-neta) | Producción primaria bruta y neta, anual | MODIS Terra MOD17A3HGF y Aqua MYD17A3HGF (500 m) | kg C/m²/año |
| [`Chl-a`](#chl-a-clorofila-a-en-el-agua) | Concentración de clorofila (agua) | Sentinel-2 (20 m), MODIS Aqua y Terra L3SMI (4,6 km) | mg m⁻³ |
| [`NDCI`](#ndci-índice-de-clorofila-de-diferencia-normalizada) | Índice de clorofila de diferencia normalizada (agua) | Sentinel-2 (20 m) | – |
| [`NDWI`](#ndwi-índice-de-agua-de-diferencia-normalizada) | Índice de agua de diferencia normalizada | Sentinel-2, Landsat, MODIS MOD09A1 y MYD09A1 (500 m, 8 días), MOD09GA y MYD09GA (500 m, diario) | – |
| [`LSWI`](#lswi-índice-de-agua-superficial-terrestre) | Índice de agua superficial terrestre | Sentinel-2 (20 m), Landsat, MODIS MOD09A1 y MYD09A1 (500 m, 8 días), MOD09GA y MYD09GA (500 m, diario) | – |
| [`MSI`](#msi-índice-de-estrés-hídrico) | Índice de estrés hídrico (SWIR1 / NIR) | Sentinel-2 (20 m), Landsat | – |
| [`NDSI`](#ndsi-índice-de-nieve-de-diferencia-normalizada) | Índice de nieve de diferencia normalizada | Sentinel-2 (20 m), Landsat, MODIS MOD10A1 y MYD10A1 (500 m) | – |
| [`SCF`](#scf-frecuencia-de-nieve) | Frecuencia de nieve | Landsat, Sentinel-2 (20 m), MODIS MOD10A1 y MYD10A1 (500 m) | % |
| [`SCD`](#scd-días-de-nieve) | Días de nieve | Landsat, Sentinel-2, MODIS MOD10A1 y MYD10A1 | días |
| [`SMOD`](#smod-día-de-deshielo) | Día de deshielo | Sentinel-2 (20 m), Landsat, MODIS MOD10A1 y MYD10A1 (500 m) | día del año |
| [`ET`](#et-y-le-evapotranspiración-y-calor-latente) | Evapotranspiración | MODIS MOD16A2GF y MOD16A2 (500 m) | kg/m²/8 días |
| [`LE`](#et-y-le-evapotranspiración-y-calor-latente) | Calor latente | MODIS MOD16A2GF y MOD16A2 | J/m²/día |
| [`LST`](#lst-temperatura-de-la-superficie) | Temperatura de la superficie | Landsat, MODIS MOD11A1 y MYD11A1 (1 km) | ºC |
| [`LST_NIGHT`](#lst-temperatura-de-la-superficie) | Temperatura de la superficie de noche | MODIS MOD11A1 y MYD11A1 (1 km), ECOSTRESS (70 m) | ºC |
| [`ALBEDO`](#albedo) | Albedo | Sentinel-2 (20 m), Landsat, MODIS MCD43A3 (500 m) | – |
| [`ARSL`](#arsl-profundidad-óptica-de-aerosoles) | Profundidad óptica de aerosoles | MODIS MCD19A2 (1 km) | – |
| [`NBR`](#nbr-y-rbr-incendios) | Índice normalizado de quema (incendios) | Sentinel-2 (20 m), Landsat | – |
| [`RBR`](#nbr-y-rbr-incendios) | Relativized Burn Ratio: severidad de un incendio, continua (compara dos periodos) | Sentinel-2 (20 m), Landsat | – |
| [`RdNBR`](#rdnbr-dnbr-relativo-incendios) | dNBR relativo: severidad de un incendio, con sus clases (compara dos periodos) | Sentinel-2 (20 m), Landsat (30 m), MODIS Terra MOD09GA y Aqua MYD09GA (500 m) | – |
| [`BURNDATE`](#burndate-fecha-de-quema) | Fecha de quema: el día del año en que ardió cada píxel | MODIS MCD64A1 (500 m, desde 2000), ESA FireCCI51 (250 m, 2001-2020) | día del año |
| [`ELEVATION`](#elevation-y-slope-elevación-y-pendiente) | Elevación | Copernicus DEM GLO-30 (30 m) | m |
| [`SLOPE`](#elevation-y-slope-elevación-y-pendiente) | Pendiente | Copernicus DEM GLO-30 | grados |
| [`ASPECT`](#aspect-orientación) | Orientación: hacia dónde mira cada ladera | Copernicus DEM GLO-30 | grados desde el norte |
| [`TWI`](#twi-índice-topográfico-de-humedad) | Índice topográfico de humedad | MERIT Hydro (90 m) | – |
| [`CANOPY_HEIGHT`](#canopy_height-y-tree_cover-altura-del-dosel-y-cobertura-arbórea) | Altura del dosel (2020) | ETH Global Canopy Height (10 m) | m |
| [`TREE_COVER`](#canopy_height-y-tree_cover-altura-del-dosel-y-cobertura-arbórea) | Cobertura arbórea (2000) | Hansen Global Forest Change v1.13 (30 m) | % |
| [`CF`](#cf-frecuencia-de-nubes) | Frecuencia de nubes | MODIS Terra MOD09GA y Aqua MYD09GA (1 km), Sentinel-2, Landsat | % |
| [`PRECIP`](#clima-precipitación-temperatura-y-balance-de-agua) | Precipitación | ERA5-Land (11 km) y TerraClimate (4,6 km), mensual; CHIRPS (5,5 km), diaria | mm/mes, mm/día |
| [`TMEAN`](#clima-precipitación-temperatura-y-balance-de-agua), [`TMIN`](#clima-precipitación-temperatura-y-balance-de-agua), [`TMAX`](#clima-precipitación-temperatura-y-balance-de-agua) | Temperatura del aire media, mínima y máxima | ERA5-Land; `TMIN` y `TMAX`, también TerraClimate | °C |
| [`PET`](#clima-precipitación-temperatura-y-balance-de-agua), [`AET`](#clima-precipitación-temperatura-y-balance-de-agua), [`CWD`](#clima-precipitación-temperatura-y-balance-de-agua) | Evapotranspiración de referencia y real, déficit hídrico climático | TerraClimate | mm/mes |
| [`SOILM`](#clima-precipitación-temperatura-y-balance-de-agua) | Humedad del suelo | TerraClimate | mm |
| [`VPD`](#clima-precipitación-temperatura-y-balance-de-agua) | Déficit de presión de vapor | TerraClimate | kPa |
| [`PDSI`](#pdsi-y-spei-índices-de-sequía) | Índice de severidad de sequía de Palmer | TerraClimate, mensual | – |
| [`SPEI1`](#pdsi-y-spei-índices-de-sequía), [`SPEI3`](#pdsi-y-spei-índices-de-sequía), [`SPEI6`](#pdsi-y-spei-índices-de-sequía), [`SPEI12`](#pdsi-y-spei-índices-de-sequía) | Índice estandarizado de precipitación-evapotranspiración de 1, 3, 6 y 12 meses | SPEIbase v2.11 (0,5°, mensual, 1901-2024) | – |
| [`BIO01`](#bio01-a-bio19-variables-bioclimáticas-de-worldclim) a [`BIO19`](#bio01-a-bio19-variables-bioclimáticas-de-worldclim) | Variables bioclimáticas (clima de 1960-1990) | WorldClim 1.4 (1 km) | °C, mm, % |
| [`ECOREGION`](#ecoregion-y-biome-ecorregiones-y-biomas) | Ecorregión de cada píxel (su código, `ECO_ID`) | RESOLVE Ecoregions 2017 (1 km) | clase, sin unidad |
| [`BIOME`](#ecoregion-y-biome-ecorregiones-y-biomas) | Bioma de cada píxel (su código, `BIOME_NUM`) | RESOLVE Ecoregions 2017 (1 km) | clase, sin unidad |

Los sensores se escriben `Sentinel-2`, `Landsat` (Landsat 5, 7 hasta mayo de 2003, 8 y 9 juntos) y `Modis`; la elevación, la
pendiente y la orientación, `Copernicus`, y el índice topográfico de humedad, `MERIT Hydro` (capas fijas, sin fechas); el clima,
`ERA5-Land`, `TerraClimate`, `CHIRPS`, `SPEIbase` y `WorldClim`; las ecorregiones y los biomas, `RESOLVE` (capas categóricas, sin
fechas). Las mayúsculas y los espacios no importan (`merit hydro` es `MERIT Hydro`). Fechas disponibles: Sentinel-2 desde el 28-3-2017, Landsat desde 1984 y MODIS desde 2000 (Aqua desde julio de
2002); todas las herramientas comprueban el periodo con ellas (ver [Las fechas de los datos](#las-fechas-de-los-datos)).

### Sensores

Cada sensor tiene su tamaño de píxel (la resolución espacial), su frecuencia y sus fechas:

| Sensor | Píxel | Una imagen cada | Desde | Para |
|---|---|---|---|---|
| Sentinel-2 | 10 m (20 m las bandas del borde rojo y del infrarrojo de onda corta, y con ellas el LSWI, el MSI, el NDSI, el NDCI, la clorofila, el CLre, el CLreB7, el NBR, el albedo y la severidad de los incendios) | unos 5 días | 28-3-2017 (reflectancia de superficie, nivel 2A) | Zonas pequeñas o con detalle (parcelas, bordes, lagunas) y periodos recientes |
| Landsat | 30 m | 16 días (8 cuando hay dos satélites a la vez) | 1984 | Series largas y tendencias de décadas. Entre mayo de 2012 y marzo de 2013 no hay imágenes |
| MODIS | 250 m a 1 km (4,6 km la clorofila) | 1 día, o compuestos de 4, 8 o 16 días según la variable | 2000 | Regiones grandes, la estacionalidad y las variables que solo da MODIS (evapotranspiración, LAI, aerosoles) |

Las nubes, el agua, la nieve o los aerosoles dejan menos imágenes útiles que estas (ver
[Filtros por píxel](#filtros-por-píxel)); cuántas hay en cada paso lo dicen los resultados (`n_images`).

Cuando un sensor tiene varias colecciones para la misma variable (el NDVI de MODIS está en MOD13Q1, de Terra, y en
MYD13Q1, de Aqua), se usa la primera del catálogo; para elegir otra, se indica `collection`
(`'MODIS/061/MYD13Q1'`) o `ref`, el número de la variable en el catálogo. La lista completa, con su número, colección,
fórmula y notas, está en cada herramienta: `list_variables` y `describe_variable` en Python y MCP, `mo_variables()`
y `mo_describe()` en R, `monitoreo list` y `monitoreo info` en la línea de comandos, y el desplegable **Variable**
del plugin de QGIS.

**Otros datos de Earth Engine.** Cualquier otra imagen o colección de imágenes de Earth Engine se calcula por su ID, en
todas las herramientas: `collection` (imágenes con fechas) o `image` (una imagen fija), con `band`, p. ej.
`IDAHO_EPSCOR/TERRACLIMATE` y `pr`, o varias bandas sumadas o promediadas en cada píxel (`band_reducer`). Ver
[Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id).

## Teledetección en pocas palabras

Lo básico para entender y usar con cuidado las variables (vale para cualquier satélite, no solo para MonitorEO):

- **Qué mide un satélite óptico.** La luz del sol que refleja la superficie en varias **bandas** del espectro: azul,
  verde, rojo, infrarrojo cercano (NIR) e infrarrojo de onda corta (SWIR). Corregida del efecto de la atmósfera, es la
  **reflectancia de superficie**, de 0 a 1; Sentinel-2, Landsat y MODIS la dan ya corregida. Las bandas **térmicas**
  miden, en cambio, la radiación que emite la superficie, y de ella se obtiene su temperatura.
- **Índices normalizados.** Casi todas las variables son índices del tipo (A − B) / (A + B) entre dos bandas en las
  que lo que interesa se comporta muy distinto: la vegetación sana refleja mucho infrarrojo cercano y absorbe el rojo;
  el agua y la nieve absorben el infrarrojo de onda corta. Van de −1 a 1 y no tienen unidades: son **indicadores
  relativos**, buenos para comparar fechas y lugares con el mismo sensor, no medidas directas de biomasa o de humedad.
- **Productos derivados.** El LAI, la evapotranspiración, la temperatura de superficie, el albedo de MODIS, los
  aerosoles y la clorofila de MODIS son estimaciones de los equipos científicos de cada misión, con modelos y supuestos
  propios y unidades físicas. Tienen una incertidumbre, que describen sus artículos de referencia (abajo).
- **El píxel mezcla lo que hay dentro.** Un píxel de Sentinel-2 (10 m) puede ser un claro del bosque; uno de MODIS
  (500 m) mezcla bosque, matorral, roca o un pueblo. En zonas pequeñas o alargadas (una laguna, un río, una parcela),
  los píxeles del borde mezclan lo de dentro con lo de fuera.
- **Nubes, sombras y nieve** tapan la superficie: MonitorEO quita esos píxeles (ver [Filtros por píxel](#filtros-por-píxel))
  y resume las imágenes que quedan. En invierno, en alta montaña, pueden quedar pocas: mira `n_images` y `n_pixels`.
- **Cada sensor da valores algo distintos.** Sus bandas no son idénticas, así que el NDVI de Sentinel-2 no es
  exactamente el de Landsat ni el de MODIS: no mezcles sensores en una serie ni en una tendencia. `Landsat` junta la
  reflectancia de superficie de la Collection 2 Level 2 de Landsat 5, 7 (hasta mayo de 2003), 8 y 9, procesada por el
  USGS. Sin ajustarlos, quedan diferencias pequeñas pero sistemáticas: con la Collection 2, en Europa, unas 0,02 de
  NDVI entre Landsat 5 y 7 y unas 0,03 entre Landsat 7 y 8 ([Trevisiol et al.,
  2024](https://doi.org/10.1109/TGRS.2023.3343071)); Landsat 8 y 9 llevan casi el mismo sensor. Por eso, por defecto,
  MonitorEO convierte la reflectancia de Landsat 5 y 7 en la de Landsat 8 y 9 ([Landsat 5 y 7
  armonizados](#filtros-por-píxel), con funciones que MonitorEO ajustó en la Collection 2). Aun así, en tendencias de
  décadas, un salto en 2013 (de Landsat 5 y 7 a Landsat 8, tras el hueco de mayo de 2012 a marzo de 2013) puede ser el
  cambio de sensor: compáralo con MODIS (desde 2000) o Sentinel-2 (desde 2017). Los datos de Landsat dados por su ID
  se toman tal cual.
- **Es una estimación.** Para decisiones de gestión, contrasta los valores con datos de campo o con el conocimiento del
  lugar.

Sobre los sensores: Sentinel-2 ([Drusch et al., 2012](https://doi.org/10.1016/j.rse.2011.11.026)), Landsat
([Wulder et al., 2019](https://doi.org/10.1016/j.rse.2019.02.015)) y MODIS
([Justice et al., 2002](https://doi.org/10.1016/S0034-4257(02)00084-6)).

## Qué mide cada variable

Qué mide cada variable del catálogo, cómo la calcula MonitorEO y qué conviene tener en cuenta al leerla. Los valores
que se dan son **orientativos**: dependen del lugar, la época y el sensor. Las bandas de Sentinel-2 que aparecen son B2
(azul), B3 (verde), B4 (rojo), B5 (borde rojo, 705 nm), B7 (borde rojo, 783 nm), B8 (infrarrojo cercano), B8A (infrarrojo cercano estrecho, 865 nm, 20 m), B11 y B12 (infrarrojo de onda corta,
20 m).

### NDVI: índice de vegetación de diferencia normalizada

- **Qué mide**: el verdor de la vegetación, ligado a su cantidad y a su actividad fotosintética. Es el índice de
  vegetación más usado.
- **En MonitorEO**: (NIR − rojo) / (NIR + rojo), con B8 y B4 en Sentinel-2 y `nir` y `red` en Landsat; en MODIS, el
  NDVI de MOD13Q1 y MYD13Q1 (compuestos de 16 días, 250 m).
- **Cómo se lee**: el agua y la nieve dan valores negativos o cercanos a 0; el suelo desnudo y la roca, bajos (en torno
  a 0,1–0,2); la vegetación densa y sana, altos (por encima de 0,6).
- **Cuidado**: se satura con vegetación muy densa (deja de subir aunque haya más hojas) y, en vegetación rala, el suelo
  que se ve entre las plantas lo cambia. Las caídas bruscas de una sola fecha suelen ser nubes o nieve sin filtrar.
  En las marismas y los llanos intermareales, parte de los cambios entre años puede ser de las [mareas](#mareas).
- **Referencias**: [Tucker (1979)](https://doi.org/10.1016/0034-4257(79)90013-0); para MODIS,
  [Huete et al. (2002)](https://doi.org/10.1016/S0034-4257(02)00096-2).

### EVI: índice de vegetación mejorado

- **Qué mide**: como el NDVI, el verdor de la vegetación, con una corrección del suelo y de la atmósfera que usa la banda
  azul.
- **En MonitorEO**: 2,5 × (NIR − rojo) / (NIR + 6 × rojo − 7,5 × azul + 1), con B8, B4 y B2 en Sentinel-2 y las mismas
  bandas en Landsat; en MODIS, el EVI de MOD13Q1 y MYD13Q1.
- **Cómo se lee**: da valores más bajos que el NDVI en la misma vegetación.
- **Cuidado**: se diseñó para saturarse menos que el NDVI en vegetación densa
  ([Huete et al., 2002](https://doi.org/10.1016/S0034-4257(02)00096-2)), pero no todos los estudios encuentran que
  detecte mejor los cambios ([Hilker et al., 2015](https://doi.org/10.1016/j.rse.2015.05.020)): no lo elijas solo por
  eso. Es más sensible a los errores de la banda azul. Sobre superficies brillantes que escapan a los filtros de píxeles
  (nieve en la sombra del relieve, nubes) el término del azul lleva el denominador a 0 o por debajo, y el EVI deja de
  tener sentido: se dispara, o da a la nieve el valor de la vegetación. Por eso, en Sentinel-2 y Landsat, los píxeles de
  cada imagen con un denominador menor que 0,5 no tienen dato. El umbral es de MonitorEO, no del artículo: en Sierra
  Nevada (noviembre de 2021) quitó el 5 % de los píxeles que pasaban los filtros, el 98 % de ellos nieve (NDSI de 0,4 o
  más), y a principios de verano casi ninguno; en pastos, maíz y selva, menos del 0,2 %.
  Se aplica también con el filtro de nieve apagado, y **no es un filtro de nieve**: la nieve con un denominador mayor se
  queda, con un EVI demasiado alto. Donde haya nieve, añade el filtro de nieve por el NDSI (`snow_ndsi`) o usa el NDVI, y
  no mezcles en una serie archivos del EVI de antes y de después de este cambio (versión 0.3.140).

### CLre y CLreB7: índice de clorofila del borde rojo

- **Qué mide**: el contenido de clorofila de la vegetación, con el borde rojo (red edge), la subida brusca de la
  reflectancia entre el rojo y el infrarrojo cercano, que se desplaza con la clorofila.
- **En MonitorEO**: NIR / borde rojo − 1 de Sentinel-2
  ([Gitelson et al., 2003](https://doi.org/10.1078/0176-1617-00887);
  [Gitelson et al., 2005](https://doi.org/10.1029/2005GL022688)). `CLre` usa B8 / B5 − 1; `CLreB7`, B7 / B5 − 1, la
  versión para Sentinel-2 de [Clevers y Gitelson (2013)](https://doi.org/10.1016/j.jag.2012.10.008). Las dos tienen
  píxel de 20 m, el de B5 (y B7).
- **Cómo se lee**: 0 sin vegetación (roca, suelo); crece con la clorofila, hasta 5 o más en vegetación densa y verde.
  Los valores negativos son agua o nieve.
- **Cuidado**: B5 es de 20 m; con B8 (10 m), `CLre` mezcla dos resoluciones. No es la clorofila del agua: para esa,
  NDCI o Chl-a. En los píxeles oscuros (bosques en laderas en sombra, en invierno) B5 está cerca de 0 y el cociente es
  ruido que crece sin límite, así que los píxeles de cada imagen con un B5 menor que 0,01, más o menos el doble de la
  [incertidumbre de una reflectancia de superficie](https://doi.org/10.1029/2007JD009662), no tienen dato. El umbral es
  de MonitorEO. En invierno deja fuera bosque en sombra (el 5,7 % de los píxeles de una zona de Peneda-Gerês, el 9 % en
  la Selva Negra), así que la media es la de las laderas con más luz; los valores justo por encima siguen siendo altos.
  Algunos píxeles pierden todos los datos de un invierno (en Peneda-Gerês, en diciembre de 2023, la cobertura pasó del
  97,5 al 89,3 %): si la cobertura cambia, parte de una tendencia de invierno puede no ser de la vegetación.

### WAVI: índice de vegetación ajustado al agua

- **Qué mide**: el verdor de la vegetación también donde hay agua debajo o alrededor (prados húmedos, vegetación
  acuática): un SAVI con el azul en lugar del rojo.
- **En MonitorEO**: 1,5 × (NIR − azul) / (NIR + azul + 0,5), con B8 y B2 de Sentinel-2 (10 m)
  ([Villa et al., 2014](https://doi.org/10.1109/JSTARS.2014.2315718)).
- **Cómo se lee**: como el SAVI, de −1 a 1; cerca de 0 o negativo en agua libre, roca y nieve; más alto cuanto más
  vegetación.
- **Cuidado**: el filtro de agua quita los píxeles de agua, donde está la vegetación acuática: como con el NDWI, las
  herramientas lo desactivan con el WAVI. En las marismas y los llanos intermareales, parte de los cambios entre años puede ser de las [mareas](#mareas).

### MSAVI2: índice de vegetación ajustado al suelo modificado

- **Qué mide**: el verdor de la vegetación donde se ve mucho suelo entre las plantas (zonas áridas, matorral, zonas
  quemadas que se recuperan, pastizales ralos de alta montaña), con menos efecto del suelo claro que el NDVI.
- **En MonitorEO**: (2 × NIR + 1 − √((2 × NIR + 1)² − 8 × (NIR − rojo))) / 2 de la reflectancia de superficie
  ([Qi et al., 1994](https://doi.org/10.1016/0034-4257(94)90134-1)), con B8 y B4 en Sentinel-2 (10 m) y `nir` y `red`
  en Landsat. Es el SAVI con un factor de suelo L que se ajusta a cada píxel, en lugar de un 0,5 fijo.
- **Cómo se lee**: de −1 a 1; suelo desnudo y roca, cerca de 0 (0,1 en la alta Sierra Nevada en verano); vegetación
  densa, de 0,6 a 0,9; más bajo que el NDVI en el mismo píxel.
- **Cuidado**: para la vegetación densa dicen más el NDVI o el EVI; el MSAVI2 es para la rala.

### TCB, TCG y TCW: Tasseled Cap de Landsat

- **Qué miden**: tres sumas ponderadas de las seis bandas reflectivas de Landsat: el **brillo** (TCB), el albedo de la
  superficie; el **verdor** (TCG), el contraste del infrarrojo cercano con las bandas visibles, la vegetación verde; y
  la **humedad** (TCW), el contraste del visible y el infrarrojo cercano con los dos infrarrojos de onda corta, el agua
  del dosel y del suelo y la estructura de un bosque.
- **En MonitorEO**: los coeficientes de [Crist (1985)](https://doi.org/10.1016/0034-4257(85)90102-6) para factores de
  reflectancia de TM (azul, verde, rojo, NIR, SWIR1, SWIR2), aplicados a la reflectancia de superficie de Landsat 5, 7,
  8 y 9, como hacen los estudios con series de Landsat:
  - TCB = 0,2043 azul + 0,4158 verde + 0,5524 rojo + 0,5741 NIR + 0,3124 SWIR1 + 0,2303 SWIR2
  - TCG = −0,1603 azul − 0,2819 verde − 0,4934 rojo + 0,7940 NIR − 0,0002 SWIR1 − 0,1446 SWIR2
  - TCW = 0,0315 azul + 0,2021 verde + 0,3102 rojo + 0,1594 NIR − 0,6806 SWIR1 − 0,6109 SWIR2
- **Cómo se leen**: sin unidad. En un verano del pinar del valle de Ordesa, TCB de unos 0,2, TCG de 0,1 a 0,16 y TCW de
  unos −0,04; el suelo desnudo y la roca suben el brillo, y un incendio, una corta o una plaga bajan la humedad, que se
  recupera más despacio que el verdor.
- **Cuidado**: las series que cruzan 2013 tienen Landsat 5 y 7 armonizados con Landsat 8 y 9 por defecto (quality
  `harmonize`); el brillo puede subir o bajar tras un incendio, así que el verdor y la humedad dicen más de la recuperación.

### GPP y NPP: producción primaria bruta y neta

- **Qué mide**: el carbono que fija la vegetación en un año, por m²: la producción primaria bruta (GPP), todo lo que
  fija la fotosíntesis, y la neta (NPP), lo que queda tras la respiración de las plantas, es decir, su crecimiento.
- **En MonitorEO**: los productos anuales de MODIS MOD17A3HGF (Terra, 2001-2025) y MYD17A3HGF (Aqua, 2003-2025), v6.1,
  con los huecos rellenados, 500 m ([Running et al., 2004](https://doi.org/10.1641/0006-3568(2004)054[0547:ACSMOG]2.0.CO;2)),
  en kg de carbono por m² y año (`kg m-2 year-1` en UDUNITS: el carbono se dice en el nombre, como en las convenciones
  CF). Se quitan sus valores de relleno (agua, zonas construidas, suelo desnudo, nieve y hielo), y no tienen filtros
  de píxeles.
- **Cómo se lee**: una imagen por año, fechada el 1 de enero: una serie con `step='annual'` (el paso por defecto en
  ellas), o un mapa de un año (o la media de varios). Un paso más corto, `deseasonalize`, y una temporada o un periodo sin
  ningún 1 de enero (p. ej. de abril a junio) no tienen datos, así que son un error; un año del periodo sin su 1 de
  enero (un periodo que empieza en junio) tampoco los tiene, y un aviso lo nombra. Con una temporada que tiene un 1 de
  enero (de octubre a mayo), el valor es el de todo el año de ese 1 de enero, no el de la temporada. Unos 0,4-0,5 kg C/m²/año de GPP y 0,25-0,3 de NPP en la alta Sierra Nevada; más de 1 en los
  bosques. La NPP puede ser negativa donde la respiración supera a la fotosíntesis.
- **Cuidado**: es un modelo (eficiencia en el uso de la luz, con la meteorología de un reanálisis y el FPAR de MODIS),
  no una medida: sus valores siguen a la vegetación y al tiempo, pero difieren de los de las torres de eddy covariance.

### LAI: índice de área foliar

- **Qué mide**: la superficie de hojas sobre cada metro cuadrado de suelo (m²/m², contando una cara de la hoja): un LAI
  de 3 son tres capas de hojas.
- **En MonitorEO**: el producto MCD15A3H de MODIS (Terra y Aqua juntos, cada 4 días, 500 m).
- **Cómo se lee**: 0 en suelo desnudo; valores de 5 o más en bosques densos.
- **Cuidado**: es una estimación de un modelo de cómo la luz atraviesa la vegetación, a partir de la reflectancia
  ([Myneni et al., 2002](https://doi.org/10.1016/S0034-4257(02)00074-3)). Con 500 m de píxel, en paisajes mezclados es
  un promedio de varias cubiertas.

### Chl-a: clorofila a en el agua

- **Qué mide**: la concentración de clorofila a del fitoplancton (mg/m³), un indicador del estado trófico del agua: más
  clorofila, más algas.
- **En MonitorEO**:
  - **MODIS** (Aqua y Terra, producto L3SMI de la NASA, 4,6 km de píxel): el algoritmo estándar de color del océano de
    la NASA, que combina cocientes de bandas ([O'Reilly et al., 1998](https://doi.org/10.1029/98JC02160)) con un índice
    para aguas pobres en clorofila ([Hu et al., 2012](https://doi.org/10.1029/2011JC007395)).
  - **Sentinel-2**: el modelo de bandas de la tabla 3b de [Llodrà-Llabrés et al. (2026)](https://doi.org/10.1029/2026WR043523),
    **calibrado solo en las pequeñas lagunas de alta montaña de Sierra Nevada** (oligo-mesotróficas: de 0,03 a 4,5 mg/m³
    en sus 56 muestras de 2020, 2021 y 2023):
    `1,0702 − 0,5751·z(B12) + 1,9729·z(B4) − 1,1902·z(B8)`, donde z es la reflectancia de la superficie de cada banda
    estandarizada con la media y la desviación típica de las muestras (las constantes de la fórmula, que dan exactamente
    los coeficientes del artículo con [sus datos](https://www.hydroshare.org/resource/36d2115b22c144d4ab3f08d3e21245a8)).
    Solo vale sobre el agua de esas lagunas, mejor a 40-60 m de la orilla y peor a menos de unos 20 m: sobre tierra, otras
    aguas (embalses, lagunas costeras) o la orilla sus valores, incluso negativos, no son clorofila. Tampoco vale en agua
    alterada por polvo sahariano: el artículo dejó fuera sus muestras de 2022, de una deposición extrema de polvo, y en
    ellas, en las mismas lagunas, el modelo da de 0,4 a 17,8 mg/m³ (la mitad por encima de 4) donde se midieron de 0,02 a
    2,8. Los valores por encima de unos 4,5 mg/m³, el máximo de sus muestras, quedan fuera de su calibración.
  - El modelo se calibró con imágenes corregidas con 6SV y MonitorEO usa la reflectancia de Sen2Cor
    (COPERNICUS/S2_SR_HARMONIZED). En lagos, Sen2Cor ha funcionado mejor que ELM
    ([Llodrà-Llabrés et al., 2023](https://doi.org/10.1016/j.jag.2023.103605)), pero no se ha comparado con 6SV en estas
    lagunas. Como cada banda se divide por una desviación típica de solo unos 0,015, una diferencia de 0,01 de
    reflectancia cambia el resultado en unos +1,3 mg/m³ en B4, −0,8 en B8 y −0,4 en B12 (la desviación típica de la
    clorofila de las muestras es de 1,1 mg/m³).
  - **En MonitorEO la Chl-a de Sentinel-2 solo tiene datos en el agua**: los píxeles de cada imagen con un NDWI mayor que 0
    (verde por encima del infrarrojo cercano, [McFeeters, 1996](https://doi.org/10.1080/01431169608948714)). En los píxeles
    interiores de las lagunas de Sierra Nevada por encima de 2500 m (de julio a octubre, de 2021 a 2023) eso conserva el 85 %
    de las observaciones despejadas; la clase de agua de Sentinel-2 (SCL), solo el 29 %; y el agua permanente del JRC,
    ninguna, porque el hielo las cubre durante meses. No es perfecto: lo pasa en torno al 2 % de las observaciones de la tierra
    alrededor de la bahía de Málaga (superficies oscuras o en sombra). Como la tierra no tiene datos, la cobertura de una
    región con tierra es baja: dibuja el polígono de la laguna, mejor que un rectángulo a su alrededor. Hasta la
    versión 0.3.170 del paquete la tierra tenía valores: no mezcles en una serie archivos de antes y de después.
  - **Fuera de Sierra Nevada cada resultado lleva un aviso**: sus valores no son clorofila. En mar abierto usa la Chl-a de MODIS, y
    en otros lagos, embalses y lagunas el [NDCI](#ndci-índice-de-clorofila-de-diferencia-normalizada), un índice y no una
    concentración. El límite es el Parque Natural de Sierra Nevada con 2 km a su alrededor: dentro también hay embalses y
    balsas para los que el modelo no está calibrado, y en ellos no hay aviso.
  - Hasta la versión 0.3.57 del paquete la Chl-a de Sentinel-2 era el modelo de B8, B3 y B4 de un borrador del artículo
    sin esa estandarización: daba unos 1,07 mg/m³ en todas partes, y esos valores no son comparables con los de ahora.
- **Cuidado: el producto de MODIS está hecho para el mar abierto.** En lagos, embalses, lagunas costeras y junto a la costa
  sus valores no son fiables, por tres razones: su algoritmo toma por clorofila el cociente entre el azul y el verde, y los
  sedimentos, la materia orgánica disuelta y el fondo también lo cambian (en el Báltico los algoritmos estándar fallan a
  menudo: [Soja-Woźniak et al., 2014](https://doi.org/10.1117/1.JRS.8.083605)); un píxel de 4,6 km mezcla agua y tierra; y
  la luz que refleja la tierra llega al sensor desde el agua que la rodea (en simulaciones de Aqua, por encima de su ruido
  incluso a 36 km de la costa: [Bulgarelli y Zibordi, 2018](https://doi.org/10.1016/j.rse.2017.12.021)). En aguas
  turbias o productivas, el [NDCI](#ndci-índice-de-clorofila-de-diferencia-normalizada) es una alternativa desde 2017: un
  índice, no una concentración, que un fondo somero también cambia.
  - **Cada resultado lleva un aviso cuando menos de la mitad del agua de la región es mar abierto**: mar de la máscara de
    agua del DEM de Copernicus sin nada más que mar a 5 km, más o menos un píxel. Es un convenio: el efecto de la tierra
    llega más lejos, así que **un resultado sin el aviso también puede estar afectado cerca de la costa**. Tampoco lo hay en el
    centro de las lagunas más anchas, que esa máscara toma por mar (Patos, Maracaibo), ni en los mares cerrados lejos de la
    costa, como el Báltico, donde el algoritmo también falla. La app de campo lo da siempre.
- **Colores**: de verde claro (poca) a verde muy oscuro (mucha), en escala logarítmica cuando el rango del mapa de MODIS
  es amplio: ver [Colores de los mapas](#colores-de-los-mapas).
- **MODIS: fechas, huecos y versiones** (las imágenes de las colecciones de Earth Engine, comprobadas el 28 de diciembre
  de 2026):
  - Los datos de Aqua acaban el 30 de noviembre de 2025 y los de Terra, el 29 de noviembre de 2025: un periodo posterior no
    tiene datos y el resultado lo avisa.
  - Aqua no tiene imágenes del 30 de julio al 5 de agosto de 2002, del 1 de julio al 24 de agosto de 2021, del 1 de noviembre
    al 3 de diciembre de 2021 ni del 1 al 14 de abril de 2022. Los huecos más largos de Terra son del 6 al 17 de agosto de
    2000, del 15 de junio al 1 de julio de 2001, del 1 de julio al 8 de agosto de 2021 y del 10 al 27 de octubre de 2022. La
    media de un mes o un año con un hueco es la de los días que quedan: con el ciclo estacional de la clorofila, la falta de
    un mes entero puede sesgar la media anual. MonitorEO avisa de esos pasos y los deja fuera de las tendencias y de las
    anomalías: ver [Los huecos dentro de una colección](#los-huecos-dentro-de-una-colección).
  - **Las imágenes vienen de varias versiones del software de la NASA.** Lo dicen sus propiedades: las anteriores al 1 de
    marzo de 2022 se hicieron hasta la primavera de 2022, y las posteriores desde noviembre de 2024, con versiones más nuevas
    y más bandas. La NASA reprocesa toda la serie de vez en cuando (la última vez, la
    [R2022](https://oceancolor.gsfc.nasa.gov/data/reprocessing/r2022/), con coeficientes y calibración nuevos), así que por
    esas fechas la colección **probablemente** mezcla dos reprocesados, pero ni la NASA ni la página de la colección lo
    dicen: es una inferencia de MonitorEO. Un salto de una serie larga hacia marzo de 2022 puede venir, por tanto, del
    procesado. En el mar de Alborán (de febrero a abril), unos 55 píxeles costeros solo tienen datos desde 2022, de unos 3750
    en total. Para una tendencia, compara la serie hasta 2021 con la completa, o usa los archivos L3 de un solo reprocesado
    de la [Ocean Color Web](https://oceancolor.gsfc.nasa.gov/). En el Mar Menor, de julio a octubre, tienen datos 3 píxeles
    hasta 2021 (5 en 2011 y 2012) y 8 desde 2022: su tendencia de 2003-2025 se quedaba con solo 4 años. Con los
    [píxeles comunes](#filtros-por-píxel) y `min_coverage=0` tiene 22 (1 de enero de 2027), pero esos píxeles pueden tener
    además otros valores desde 2022 por el procesado.
  - **Su distribución es asimétrica**: unos pocos píxeles con mucha clorofila suben la media de una región (en el
    mar de Alborán, de febrero a abril de 2025, la media es 0,80 mg/m³ y la mediana 0,38). Calcula también la mediana
    espacial (`stat='median'`) para contrastar la media: la clorofila del mar sigue más o menos una distribución
    log-normal ([Campbell, 1995](https://doi.org/10.1029/95JC00458)).

### NDCI: índice de clorofila de diferencia normalizada

- **Qué mide**: la clorofila a en aguas turbias y productivas (embalses, lagunas, estuarios), donde los algoritmos del
  océano fallan ([Mishra y Mishra, 2012](https://doi.org/10.1016/j.rse.2011.10.016)).
- **En MonitorEO**: (B5 − B4) / (B5 + B4) de Sentinel-2: el borde rojo, donde la clorofila refleja, frente al rojo,
  donde absorbe.
- **Cómo se lee**: sube con la clorofila. Es un índice relativo, no una concentración: para pasar a mg/m³ hay que
  calibrarlo con muestras de agua.
- **Solo el agua**: en tierra el NDCI tiene valor, pero no es clorofila del agua. Si más del 5 % de la región no es agua, el
  resultado (serie, tendencia, anomalías, comparación, estadísticas o superficies) lleva un **aviso** con ese porcentaje. Para
  quedarte solo con el agua, dibuja su contorno o pon la condición `where` `[{"variable": "NDWI", "sensor": "Sentinel-2",
  "min": 0}]`. En el sitio Ramsar del Mar Menor (julio a octubre, 2017-2026) el 12 % no es agua: la media de 2022 es −0,023 con todo
  y −0,040 solo con el agua, y toda la diferencia entre años es de 0,03. El límite del 5 % es de MonitorEO.
- **Una sola máscara para todo el periodo**: esa condición usa el NDWI medio del periodo, no el de cada imagen. Una
  floración densa en la superficie, o el reflejo del sol, puede reflejar más infrarrojo que verde y parecer tierra ese día:
  en la Albufera de Valencia, el 14 de junio de 2022, el NDWI de la imagen era negativo en el 81 % de los píxeles que son agua en
  la media del año. Una floración que dure casi todo el periodo sí puede quedar fuera: compruébalo en el mapa.
- **Colores**: la rampa de la clorofila, de verde claro (menos) a verde oscuro (más); sus cambios, tendencias y anomalías van de
  azul (menos) a marrón (más), porque más clorofila en una laguna no es una mejora ([Colores de los
  mapas](#colores-de-los-mapas)).
- **En el Mar Menor**: el NDCI de MonitorEO no está calibrado allí. Si necesitas mg/m³, hay modelos publicados con Sentinel-2 y
  muestras de la laguna: [Zhan et al. (2022)](https://doi.org/10.23818/limn.41.18), con (R560 + R705) / (R560 + R665) y un error (RMSE)
  de 2,6 mg/m³, y [Caballero et al. (2022)](https://doi.org/10.3390/rs14122744), con Sentinel-2 y Landsat 8 en 2021 y un error mediano
  de 0,41 mg/m³. Corrigen la atmósfera con procesadores para el agua (C2RCC y ACOLITE), no con el de las imágenes de
  MonitorEO (Sen2Cor), así que sus coeficientes no se pueden aplicar sin más a estas reflectancias.
- **Cuidado**: el filtro de agua está desactivado por defecto. En los márgenes poco profundos, las praderas marinas, las macroalgas y
  el fondo suben el NDCI sin que haya más clorofila en el agua: las plantas sumergidas también reflejan en el borde rojo, y
  esa señal se ve donde hay poca agua encima y casi se pierde a más profundidad ([Dierssen et al.,
  2019](https://doi.org/10.3390/rs11141664)). En agua clara y oscura B5 y B4 están cerca de 0 y el índice es ruido, a
  menudo muy por debajo de 0, así que los píxeles de cada imagen con B5 + B4 menor que 0,02 (una reflectancia media de
  0,01, más o menos el doble de la [incertidumbre de una reflectancia de superficie](https://doi.org/10.1029/2007JD009662))
  no tienen dato. El umbral es de MonitorEO. En 16 km² del Mar Menor la media de noviembre de 2021 era −0,56 con todos
  los píxeles, y solo el 1 % de ellos pasa el umbral; de mayo a agosto pasan todos, y en la Albufera de Valencia, rica en
  clorofila, 2021 no cambia. Un paso con pocos píxeles sigue siendo poco seguro: mira `n_pixels` o pide una cobertura
  mínima (`min_coverage`). No mezcles en una serie archivos del NDCI de antes de este cambio (hasta la versión 0.3.158 del
  paquete) con otros posteriores.

### NDWI: índice de agua de diferencia normalizada

Hay dos índices con este nombre, y MonitorEO usa uno u otro según el sensor:

- **Sentinel-2 y Landsat: el NDWI de agua libre** ([McFeeters, 1996](https://doi.org/10.1080/01431169608948714)),
  (verde − NIR) / (verde + NIR), con B3 y B8 en Sentinel-2. El agua da valores positivos y la vegetación y el suelo,
  negativos: sirve para delimitar **agua abierta** (embalses, lagos, lagunas). El umbral que separa el agua
  cambia de un sitio a otro: 0 es solo un punto de partida. **El agua turbia o muy somera, y la que tiene plantas dentro, puede
  quedar por debajo de 0**: para los cultivos inundados, mira [la inundación de los arrozales](#la-inundación-de-los-arrozales).
- **MODIS: el NDWI de agua de la vegetación**
  ([Gao, 1996](https://doi.org/10.1016/S0034-4257(96)00067-3)), con el NIR (banda 2) y un infrarrojo de ~1,24 µm
  (banda 5): sube con el agua de las hojas. **No es comparable** con el de Sentinel-2 y Landsat. Sin `collection`, el
  de la reflectancia de superficie de 8 días a 500 m de Terra, `MODIS/061/MOD09A1` (desde el 18-2-2000; el de Aqua,
  `'MODIS/061/MYD09A1'`, desde el 4-7-2002), con los filtros de píxeles de su banda `StateQA` (nubes, sombras de nubes,
  agua, nieve y aerosoles altos). El NDWI calculado por Earth Engine con la reflectancia diaria,
  `collection='MODIS/MOD09GA_006_NDWI'` (463 m, de 2000 a febrero de 2023), se queda, para que no cambien los
  resultados calculados con él. Para valores diarios, mira [el NDWI y el LSWI diarios de
  MODIS](#ndwi-y-lswi-diarios-de-modis).
- **Cuidado**: con el NDWI de agua libre el filtro de agua está desactivado por defecto, porque quitaría justo lo que se
  quiere medir. En las costas con marea, cada imagen tiene otro nivel de agua: ver [mareas](#mareas). **Con Landsat, desactiva también el de aerosoles** (`{'aerosols': False}`, o `'auto'`): la banda de calidad de Landsat 8 y 9 marca gran parte del agua libre como aerosol alto, y la de
  Landsat 5 y 7 no tiene esa marca, así que una serie cambiaría en 2013. En la laguna de Fuente de Piedra (Málaga) marcó
  hasta el 96 % de los píxeles de agua de una fecha; con él, las hectáreas inundadas cada primavera se separaban de las de
  Sentinel-2 149 ha de media (2018 a 2026), y 18 ha sin él. El complemento de QGIS, la app de Earth Engine y la app de campo
  lo desactivan solos; las demás herramientas avisan.
- **El NDWI medio de una región no es la superficie de su agua**. Si una fracción *f* de la región es agua, su media es
  *f* · W + (1 − *f*) · L, con W la media del NDWI del agua y L la de la tierra. Cambia con *f*, pero también con la turbidez o
  la profundidad del agua (W) y con la vegetación y el suelo que la rodean (L), que son la mayoría de los píxeles cuando la
  región es mucho mayor que el agua. Para saber cuánta agua hay, usa la [superficie por clase](#superficie-por-clase) con el
  corte 0, que da las hectáreas de agua abierta (0 o más) de cada periodo. Las series, las tendencias, las comparaciones de periodos,
  las anomalías y la recuperación lo avisan cuando el estadístico de la región es la media o la mediana de este NDWI (no del
  de MODIS, que es de la vegetación). Los mapas son de cada píxel y no tienen este problema.
  - **Un ejemplo**: un rectángulo de 80 km² con el embalse de La Viñuela (Málaga), Sentinel-2, septiembres de 2022 a 2025,
    calculado con MonitorEO. El año con menos agua fue 2023, pero la media más baja fue la de 2024, porque bajó el NDWI de la
    tierra; y de 2022 a 2023 la media subió mientras el agua bajaba:

    | Septiembre | Agua (NDWI de 0 o más) | Media de la región | Media del agua (W) | Media de la tierra (L) |
    |---|---|---|---|---|
    | 2022 | 150 ha | −0,382 | 0,76 | −0,403 |
    | 2023 | 128 ha | −0,373 | 0,82 | −0,393 |
    | 2024 | 180 ha | −0,410 | 0,90 | −0,440 |
    | 2025 | 338 ha | −0,369 | 0,77 | −0,419 |

    Las hectáreas también dependen del umbral: compruébalas con otros cortes (p. ej. −0,1 y 0,1) antes de comparar años.
- **Reflectancia por debajo de 0**: la corrección atmosférica deja el infrarrojo cercano del agua clara algo por debajo
  de 0. En Sentinel-2 y Landsat cuenta como 0 (un NDWI de 1, agua), en vez de dejar el píxel sin dato.
- **Comprobado en 14 masas de agua** (primaveras y veranos de 2018, 2021 y 2024, la superficie con un NDWI mayor que 0 de
  Landsat frente a la de Sentinel-2): sin el filtro de aerosoles y con las reflectancias por debajo de 0 como 0, 8 se acercaron
  mucho a Sentinel-2 (la diferencia media en el lago de Ohrid pasó del 25 % de su superficie al 0,2 %, y en el Mar Menor del
  22 % al 0,2 %), 5 quedaron más o menos igual y una empeoró. Dos límites:
  - **Lagos oscuros** (de turba o profundos, como Sanabria, el lago Ness o el Katrine): el NDWI de Landsat es allí casi 0, con
    el filtro o sin él, así que el umbral 0 pierde gran parte del agua. Usa Sentinel-2, o un umbral menor comprobado en el sitio.
  - **Laderas en sombra en invierno**: las caras norte oscuras o nevadas pueden parecer agua (unos cientos de hectáreas más en
    las cumbres de Sierra Nevada de noviembre a enero). Da como región la masa de agua, no toda la montaña, o quédate solo con el
    terreno llano (*Solo los píxeles donde*, pendiente menor de 5°).

### LSWI: índice de agua superficial terrestre

- **Qué mide**: el agua de la vegetación y la humedad del suelo: baja con la sequía y sube tras las lluvias o con el
  riego ([Xiao et al., 2004](https://doi.org/10.1016/j.rse.2004.03.010)).
- **En MonitorEO**: (NIR − SWIR1) / (NIR + SWIR1), con B8 y B11 en Sentinel-2 (20 m) y `nir` y `swir1` en Landsat: la
  fórmula del NDWI de Gao con el infrarrojo de ~1,6 µm. En MODIS, las bandas 2 y 6 de la reflectancia de superficie de
  8 días a 500 m, las del artículo: `collection='MODIS/061/MOD09A1'` (Terra, la primera) o `'MODIS/061/MYD09A1'`
  (Aqua), con los filtros de píxeles de su banda `StateQA`. Para valores diarios, mira [el NDWI y el LSWI diarios de
  MODIS](#ndwi-y-lswi-diarios-de-modis).
- **Cómo se lee**: más alto, más agua.
- **Otros nombres de la misma fórmula**: **NDMI**, índice de humedad de diferencia normalizada
  ([Wilson y Sader, 2002](https://doi.org/10.1016/S0034-4257(01)00318-2)), y **NDII**, índice infrarrojo de diferencia
  normalizada (Hardisky et al., 1983, *Photogrammetric Engineering and Remote Sensing*, 49(1), 77–83; ver
  [Sriwongsitanon et al., 2016](https://doi.org/10.5194/hess-20-3361-2016)). No son variables
  del catálogo: el error de `NDMI` lleva al `LSWI`, y las búsquedas de variables también. No lo confundas con el NDWI de Sentinel-2 y Landsat, el de
  [McFeeters (1996)](https://doi.org/10.1080/01431169608948714) con el verde y el infrarrojo cercano, que mide el **agua
  libre**; el NDWI de MODIS es el de [Gao (1996)](https://doi.org/10.1016/S0034-4257(96)00067-3), del agua de la
  vegetación, con otro infrarrojo (1,24 µm).
- **Cuidado**: suma la señal de las hojas y la del suelo, y no las separa.

#### La inundación de los arrozales

¿Cuántas hectáreas de arrozal están inundadas? El NDWI con el corte 0 no lo dice: su agua tiene pocos centímetros y es turbia,
así que el suelo del fondo y el sedimento suben el infrarrojo cercano, y pronto también las plántulas. El infrarrojo de onda
corta del LSWI lo absorbe una lámina fina de agua, aunque sea turbia.

- **La base**: en las semanas de la inundación y el trasplante, el LSWI se acerca al NDVI o lo supera, lo que no pasa con el
  cultivo crecido. [Xiao et al. (2005)](https://doi.org/10.1016/j.rse.2004.12.009) cartografían así los arrozales del sur de
  China, y [Xiao et al. (2006)](https://doi.org/10.1016/j.rse.2005.10.004) los del sur y sudeste de Asia, con imágenes de 8 días
  de MODIS; su regla es LSWI + 0,05 ≥ NDVI o EVI (según la describen
  [Teluguntla et al., 2015](https://doi.org/10.3390/rs70708858)). En las marismas y arrozales de Doñana,
  [Kordelas et al. (2018)](https://doi.org/10.3390/rs10060910) usan también el infrarrojo de onda corta de Sentinel-2, y en la
  Albufera de Valencia [Cavallo et al. (2021)](https://doi.org/10.3390/rs13173525) dejan el NDWI para el agua abierta y añaden
  otros índices para la somera.
- **En MonitorEO**: la [superficie por clase](#superficie-por-clase) del LSWI con un corte, solo en las semanas de la inundación
  (**Season**), y el NDVI de esas mismas semanas, para ver que el cultivo aún no está verde: **un cultivo verde también tiene un
  LSWI alto**. No es la regla de Xiao et al., que compara los dos índices en cada píxel, sino una versión más simple.
  **Desactiva el filtro de agua** (`{'water': False}`): en el LSWI y el NDVI está activado por defecto, y quita los campos que la
  imagen marca como agua.
- **Un ejemplo**: Isla Mayor (Sevilla, 11.472 ha, la mayoría arrozales), Sentinel-2, medianas de cada junio, cuando están
  inundados, y de cada agosto, cuando el arroz está verde. Hectáreas calculadas con MonitorEO el 31 de diciembre de 2026:

  | Año | Junio: NDWI de 0 o más | Junio: LSWI de 0,1 o más | Agosto: NDVI de 0,5 o más |
  |---|---|---|---|
  | 2018 | 3195 | 10.051 | 9420 |
  | 2019 | 154 | 9720 | 8947 |
  | 2020 | 3260 | 9641 | 9048 |
  | 2021 | 360 | 4820 | 4565 |
  | 2022 | 62 | 2437 | 2234 |
  | 2023 | 19 | 83 | 49 |
  | 2024 | 569 | 6755 | 6506 |
  | 2025 | 201 | 9758 | 9273 |

  El LSWI de junio sigue al cultivo verde de agosto en los ocho años, también en la sequía de 2021 a 2023; el NDWI no: vio 154 ha
  de agua en 2019 y 201 en 2025, con unas 9000 ha de cultivo después. En junio el NDVI es menor de 0,3 en el 95 % del municipio o
  más, salvo en 2019 (75 %). En agosto el LSWI es de 0,1 o más en casi las mismas hectáreas (9915 en 2025): entonces
  el cultivo verde basta para dar un LSWI alto, así que ya no dice si hay agua debajo (puede haberla). Con el filtro de agua por defecto, junio de 2024 perdía 915 ha de LSWI de 0,1 o más.
- **Los límites**: es un solo sitio, y la comparación es entre dos índices del mismo satélite, no con datos de campo ni con el
  cultivo declarado. El corte 0,1 se eligió aquí con 2024 y 2025: comprueba el tuyo con otros (0 y 0,2) y con el color real. **Las
  hectáreas son de suelo inundado o saturado**: un suelo mojado y otro bajo unos centímetros de agua reflejan un infrarrojo de
  onda corta parecido, y no los distingue (Cavallo et al., 2021, en la inundación invernal de la Albufera), así que también
  cuentan la lluvia sobre el suelo desnudo y otros riegos. Las semanas de la inundación cambian con el sitio y el año:
  mira antes el LSWI y el NDVI mensuales.

```python
import monitoreo.services as mo
arrozal, junio, con_agua = {'admin3': '41902'}, ['06-01', '06-30'], {'water': False}
f = mo.area_by_class(arrozal, 'LSWI', 'Sentinel-2', '2018-01-01', '2025-12-31', season=junio, breaks=[0.1],
                     step='annual', quality=con_agua)
v = mo.area_by_class(arrozal, 'NDVI', 'Sentinel-2', '2018-01-01', '2025-12-31', season=junio, breaks=[0.3],
                     step='annual', quality=con_agua)      # ¿aún no está verde el cultivo en esas semanas?
# de un solo año, solo los píxeles que aún no están verdes
sin_verde = [{'variable': 'NDVI', 'sensor': 'Sentinel-2', 'metric': 'median', 'max': 0.3, 'quality': con_agua}]
o = mo.area_by_class(arrozal, 'LSWI', 'Sentinel-2', '2025-06-01', '2025-06-30', breaks=[0.1], quality=con_agua,
                     where=sin_verde)
```

Con un paso, la condición (`where`) tomaría el NDVI de todo el periodo, no el de cada año: por eso es para un solo año.

Cavallo, C., Papa, M. N., Gargiulo, M., et al. (2021). Continuous monitoring of the flooding dynamics in the Albufera Wetland
(Spain) by Landsat-8 and Sentinel-2 datasets. *Remote Sensing*, 13(17), 3525. https://doi.org/10.3390/rs13173525

Kordelas, G. A., Manakos, I., Aragonés, D., et al. (2018). Fast and automatic data-driven thresholding for inundation mapping
with Sentinel-2 data. *Remote Sensing*, 10(6), 910. https://doi.org/10.3390/rs10060910

Teluguntla, P. G., Ryu, D., George, B., et al. (2015). Mapping flooded rice paddies using time series of MODIS imagery in the
Krishna River Basin, India. *Remote Sensing*, 7(7), 8858-8882. https://doi.org/10.3390/rs70708858

Xiao, X., Boles, S., Liu, J., et al. (2005). Mapping paddy rice agriculture in southern China using multi-temporal MODIS
images. *Remote Sensing of Environment*, 95(4), 480-492. https://doi.org/10.1016/j.rse.2004.12.009

Xiao, X., Boles, S., Frolking, S., et al. (2006). Mapping paddy rice agriculture in South and Southeast Asia using
multi-temporal MODIS images. *Remote Sensing of Environment*, 100(1), 95-113. https://doi.org/10.1016/j.rse.2005.10.004

### NDWI y LSWI diarios de MODIS

- **Qué son**: el NDWI (bandas 2 y 5) y el LSWI (bandas 2 y 6) de MODIS, como arriba, con la reflectancia de superficie
  diaria a 500 m de Terra, `collection='MODIS/061/MOD09GA'` (desde el 24-2-2000), o de Aqua, `'MODIS/061/MYD09GA'`
  (desde el 4-7-2002), Colección 6.1. Solo se calculan si se da la colección: sin ella, el NDWI y el LSWI de MODIS son
  los de 8 días de `MOD09A1`.
- **Filtros de píxeles**: los de su banda `state_1km` (nubes, sombras de nubes, agua, nieve y aerosoles altos), como la
  reflectancia de 8 días.
- **Ángulo cenital de visión** (`{'view_zenith': 40}`, por defecto): una imagen diaria de MODIS guarda toda la franja
  de barrido, y lejos del nadir sus píxeles son mayores (hasta unos 2 × 4,8 km en el borde) y atraviesan más atmósfera,
  así que solo se quedan los píxeles vistos a 40° o menos (banda `SensorZenith`); da otros grados
  (`{'view_zenith': 30}`) o `false` para todos los píxeles. La reflectancia de 8 días ya se queda, entre otros
  criterios, con la observación de cada píxel de menor ángulo de visión. En la línea de órdenes, `--view-zenith 30` (u
  `off`); en QGIS y en la app de Earth Engine, la casilla **Only the pixels seen at a view zenith angle of at most
  (degrees)** (en QGIS, **View zenith angle of at most (degrees)**) con sus grados, solo para estas cuatro variables. El mismo filtro (40° por defecto, otros grados o
  `false`) se aplica también al RdNBR de MODIS (al NBR de antes y de después del incendio) y a la frecuencia de nubes
  (CF) de MODIS, que usan esas mismas imágenes diarias.
- **Cuándo usarlos**: para cambios de pocos días (una inundación, un riego, los primeros días tras una tormenta) o para
  tener más imágenes en lugares nubosos; para series de meses o años, los de 8 días tienen menos huecos y menos ruido.

### MSI: índice de estrés hídrico

- **Qué mide**: el estrés hídrico de la vegetación: el infrarrojo medio (~1,6 µm) lo absorbe el agua de las hojas, y
  el infrarrojo cercano no, así que su cociente crece cuando las hojas se secan
  ([Hunt y Rock, 1989](https://doi.org/10.1016/0034-4257(89)90046-1)).
- **En MonitorEO**: SWIR1 / NIR de la reflectancia de superficie, con B11 y B8 en Sentinel-2 (20 m) y `swir1` y `nir`
  en Landsat.
- **Cómo se lee**: **más alto es más seco**: por debajo de 1, más o menos, en vegetación verde y con agua; por encima
  de 1,5 en vegetación seca y suelo desnudo (en torno a 0,9-1 en la roca y los canchales de la alta Sierra Nevada); no
  tiene límite superior.
- **Cuidado**: es el LSWI visto al revés, con las mismas bandas (LSWI = (1 − MSI) / (1 + MSI)): no le añade
  información, pero lo usan muchos estudios de sequía y perturbaciones. Los píxeles de cada imagen con un infrarrojo
  cercano menor que 0,01 (sombra profunda, agua) no tienen dato, como en el CLre: ahí el cociente es ruido y crece sin
  límite.

### NDSI: índice de nieve de diferencia normalizada

- **Qué mide**: la nieve, que refleja mucho en el visible y absorbe el infrarrojo de onda corta (las nubes reflejan en
  los dos) ([Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P)).
- **En MonitorEO**:
  - **Sentinel-2 y Landsat**: (verde − SWIR1) / (verde + SWIR1), con B3 y B11 en Sentinel-2; de −1 a 1.
  - **MODIS** (MOD10A1 y MYD10A1, diarios, 500 m): la banda `NDSI_Snow_Cover`, el NDSI de la colección 6 **en una
    escala de 0 a 100**, no de −1 a 1.
- **Cómo se lee**: los productos clásicos daban por nieve un NDSI de 0,4 o más, pero la nieve en los bordes o bajo los
  árboles da valores menores; por eso MODIS da ahora el propio NDSI en vez de un sí o no
  ([Riggs et al., 2017](https://doi.org/10.5194/essd-9-765-2017)).
- **Cuidado**: el filtro de nieve quita justo lo que mide: desactívalo (`{'snow': False}` o `'auto'`).

### SCF: frecuencia de nieve

- **Qué mide**: con qué frecuencia hay nieve o hielo en cada píxel: de todas las veces que el satélite lo vio sin nubes
  en el periodo, el porcentaje en que tenía nieve, de 0 a 100 %. Un píxel visto sin nubes 25 veces en una temporada, 6 de
  ellas con nieve, tiene una SCF del 24 %.
- **En MonitorEO**: con Landsat (30 m; Landsat 5, 7 hasta mayo de 2003, 8 y 9), con Sentinel-2 (20 m, desde 2017) y
  con MODIS (500 m), estos dos más abajo. En cada imagen de Landsat, cada píxel tiene nieve (100) o no (0):
  - **Al sol**: nieve si NDSI ≥ 0,35, verde > 0,1 e infrarrojo cercano > 0,1 (reflectancia de superficie). Las dos
    últimas condiciones descartan superficies oscuras y agua, que también pueden dar un NDSI alto. Se quitan los píxeles
    que Landsat marca como agua.
  - **En la sombra del relieve**: en invierno el sol está bajo y las laderas norte empinadas quedan en sombra. La nieve
    en sombra solo recibe luz difusa y no llegaría a esos umbrales, y allí la reflectancia de superficie de Landsat 8 y 9
    sale negativa. Por eso la sombra se calcula en cada imagen con la posición del sol y el modelo de elevaciones SRTM
    (`hillShadow` de Earth Engine, con un alcance de 70 píxeles, 2,1 km), y un píxel en sombra **por encima de 1500 m**
    tiene nieve si su NDSI ≥ 0,35 y su verde ≥ 0,08 en la reflectancia en el techo de la atmósfera (TOA). **Por debajo
    de 1500 m**, un píxel en sombra queda sin dato: allí casi nunca hay nieve y el umbral no se pudo comprobar. En
    sombra no se hace caso de la marca de agua: allí marca sombra, no agua.
  - **Nubes**: se quitan los píxeles marcados como nube o con confianza de nube media o alta (bits 3 y 9 de
    `QA_PIXEL`); las sombras de las nubes no se quitan. Solo se usan las escenas con menos de un 80 % de nubes.
  - **Con MODIS** (Terra MOD10A1 desde 2000, Aqua MYD10A1 desde julio de 2002; 500 m, una imagen al día), del producto
    diario de nieve: nieve si `NDSI_Snow_Cover` ≥ 35 (un NDSI de 0,35, el mismo umbral) y sin nieve de 0 a 34; las
    nubes, el agua, la noche y los demás valores de relleno (200 a 255) quedan sin dato. No tiene regla de sombra: su
    NDSI ya viene del producto de la NASA ([Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P);
    [Riggs et al., 2017](https://doi.org/10.5194/essd-9-765-2017)). En la ZEC Sierra Nevada da la misma SCF por
    temporada que el estudio del OBSNEV con MODIS (0,04 puntos de diferencia media, 2008-09 a 2021-22). **No necesita
    regla de sombra**: su NDSI es el de la reflectancia TOA, sin umbrales de brillo, y los filtros del producto (el de
    baja reflectancia visible) no le quitan la nieve en sombra. Comprobado frente a la SCF de Landsat 8 y 9, con su
    regla de sombra, en los 112 días con los dos de noviembre a mayo, de 2014-15 a 2024-25, en la alta Sierra Nevada:
    MODIS Terra vio el 98,4 % de la nieve de Landsat en la sombra del relieve (píxeles de 500 m al menos a medias en
    sombra) y el 98,4 % al sol.
  - **Con Sentinel-2** (desde marzo de 2017, una imagen cada 5 días): las mismas reglas que Landsat con sus bandas
    verde (B3), infrarrojo cercano (B8) y SWIR1 (B11, de 20 m, así que la SCF es de 20 m). Al sol, la reflectancia de
    superficie (L2A); en la sombra del relieve, por encima de 1500 m, la TOA de la misma escena (Level-1C), con el sol
    medio de cada escena. Las nubes, con Cloud Score+ (`cs_cdf` por debajo de 0,6; [Pasquarella et al.,
    2023](https://doi.org/10.1109/CVPRW59228.2023.00206)), siempre, sea cual sea `quality`, y el agua con la clase 6 de
    la SCL; solo las escenas con menos de un 80 % de nubes. Comprobado en la ZEC Sierra Nevada, temporadas 2017-18 a
    2025-26 ([Gascoin et al., 2019](https://doi.org/10.5194/essd-11-493-2019), con Sentinel-2):
    - los mismos días que Landsat (238 días): coinciden el 99,6 % de los píxeles al sol y el 95 % en la sombra (con la
      reflectancia de superficie en la sombra, el 92,7 %: por eso la TOA);
    - Cloud Score+ no toma la nieve por nube: marca como nube el 4 % de los píxeles con nieve sin nubes según MODIS a la
      misma hora, y el 8 % de los sin nieve (la SCL, el 7 % y el 10 %);
    - por temporada, su SCF queda a +0,2 puntos de media de la de Landsat y a −0,4 de la de MODIS Terra; cada píxel
      tiene unas 35 a 41 observaciones sin nubes por temporada (Landsat, de 10 a 24).

  La SCF de un píxel es la **media** de sus imágenes, así que su métrica es siempre la media (`metric='mean'`), también
  en los mapas, cuya métrica por defecto es la mediana: las demás métricas dan un error, y QGIS y la app de Earth Engine
  la ponen solos. La SCF de una región (con el estadístico `mean`) es la media de la SCF de sus píxeles.
- **Cómo se lee**: 0 % es un píxel que nunca se vio con nieve; 100 %, siempre. Para la temporada de nieve de cada año,
  usa una temporada como `['10-01', '05-31']` con el paso anual: cada valor es el de una temporada, que los gráficos y
  las tablas llaman 2020-21 (de octubre de 2020 a mayo de 2021; ver
  [los nombres de las temporadas](#los-nombres-de-las-temporadas)). `n_images` dice cuántas imágenes entraron en cada valor.
- **Cuidado**:
  - Los umbrales (NDSI 0,35, verde 0,1 y 0,08, 1500 m) se fijaron y comprobaron en **Sierra Nevada**, en el estudio de
    la nieve del macizo y de sus lagunas glaciares del OBSNEV (1985–2026). En otros lugares, y sobre todo el límite de
    1500 m de la regla de la sombra, compruébalos antes de fiarte de los valores.
  - El NDSI no distingue la nieve del hielo: sobre un lago, «nieve» quiere decir lago helado o nevado.
  - Sus filtros por píxel son fijos: siempre quita las nubes y el agua, y nunca la nieve ni los aerosoles; `quality` no
    los cambia. En la app de Earth Engine y en QGIS las casillas salen en gris, con las de nubes y agua marcadas.
  - El SRTM cubre de 60° N a 56° S: fuera no hay sombra ni dato.
  - **Una temporada que no ha terminado**: su SCF es la media de las imágenes que hay, y las de otoño tienen menos nieve
    que la temporada completa. En el Parque Nacional de Sierra Nevada, el 27 de diciembre de 2026, la temporada 2026-27
    tenía una SCF del 0,7 % (z = -3,47), con solo sus 3 primeros meses. **Se deja fuera** de las anomalías, la
    recuperación, las tendencias y las comparaciones, con un aviso, igual que una temporada pasada que corta el periodo: ver
    [Temporadas incompletas](#temporadas-incompletas).
  - Como las demás variables de Landsat, una serie de décadas mezcla Landsat 5 y 7 con 8 y 9, y entre mayo de 2012 y
    marzo de 2013 no hay imágenes.

```python
# SCF de cada temporada de nieve (octubre a mayo) en el Parque Nacional de Sierra Nevada
mo.time_series({'wdpa_id': 389011}, 'SCF', 'Landsat', '1990-10-01', '2025-05-31', step='annual', metric='mean',
               season=['10-01', '05-31'])
```

### SCD: días de nieve

- **Qué mide**: cuántos días tuvo nieve o hielo cada píxel en una temporada, un año o un mes, de 0 a los días del
  periodo: la frecuencia de nieve (SCF) pasada a días, lo que la literatura llama persistencia de la nieve.
- **En MonitorEO**: con Landsat (30 m, desde 1984), con Sentinel-2 (20 m, desde 2017) y con MODIS Terra (MOD10A1,
  desde 2000) y Aqua (MYD10A1, desde julio de 2002), de 500 m. Sale de las mismas imágenes que la SCF de su sensor (nieve = 100, sin nieve = 0, con sus reglas y
  sus filtros fijos), mes a mes:

  días = suma de los meses de (SCF del mes / 100 × días de ese mes en el periodo)

  Un mes sin ninguna imagen sin nubes en un píxel toma la SCF de los demás meses (su media, ponderada por sus días), así
  que el resultado es la SCF ponderada por meses × los días del periodo; si todos los meses tienen imágenes, es la suma
  de arriba. Su métrica es siempre `days` (`metric='days'`), también en los mapas; entre años (`interannual`) y sobre la
  región, cualquiera. QGIS y la app de Earth Engine la ponen solos.
- **Cómo se lee**: con el paso anual y la temporada `['10-01', '05-31']`, los días de nieve de cada temporada (cuenta en
  el año en que empieza); con el paso mensual, los de cada mes. En un mapa de todo el periodo (`temporal='period'`), con
  temporada, la media de los días de cada temporada; sin temporada, la de cada 12 meses desde el primer día: un periodo
  de un año o menos da sus días, y uno de varios años, la media por año. Las tendencias dan días por año.
- **Gráfico y tabla**: las series de días de nieve se dibujan con **una barra por paso** (de cada temporada, mes o día),
  las de varias regiones una al lado de otra, con su tabla debajo o al lado: en todas las herramientas (Python, línea
  de comandos, servidor MCP, asistente, QGIS, R, app de Earth Engine y visor de resultados). Con el paso diario
  (`step='daily'`), una barra y una fila por **cada día con imágenes**: la parte de sus píxeles sin nubes con nieve, de
  0 a 1 día (0,8 = el 80 % de los píxeles vistos ese día tenían nieve). Un día con imágenes pero todo nubes sale sin
  barra (en la tabla, sin valor y con 0 píxeles válidos). Para ver qué días hubo nieve, MODIS tiene una imagen cada
  día; Sentinel-2, una cada 5; Landsat, una cada 8 a 16.
- **Cuidado**:
  - Es una **estimación**: con Landsat hay una imagen cada 8 a 16 días, menos con nubes, y los días salen de las que
    hay. Mira `n_images`: con pocas imágenes el valor es poco fiable (p. ej. la temporada 2011-12 tiene 2, porque
    MonitorEO no usa Landsat 7 después de mayo de 2003 y Landsat 8 empieza en 2013). Sentinel-2, con una imagen cada 5
    días desde 2017, los sigue mejor que Landsat, y MODIS, con una imagen al día, mejor aún, pero con píxeles de 500 m.
  - Comprobado en la ZEC Sierra Nevada (temporadas 2008-09 a 2021-22): la SCF de MODIS coincide con la del estudio del
    OBSNEV (0,04 puntos de diferencia media), y los días de Landsat y de MODIS siguen a la SCF × los días de la
    temporada, algo por encima cuando los meses de más nieve son los más nublados. En las temporadas 2017-18 a 2025-26,
    los días de Sentinel-2 siguen a los de MODIS Terra (correlación de 0,95 entre temporadas; Landsat, 0,89), unos 2
    días por debajo de media.
  - **Una temporada o un mes que no ha terminado** (también si el periodo acaba hoy), o una temporada, un año o un mes
    cuyos datos empiezan o acaban dentro: sus días de nieve salen solo de la parte vista, así que en diciembre una
    temporada tiene la poca nieve del otoño. Un aviso la nombra en la serie, y las anomalías estandarizadas, la
    recuperación, las tendencias y las comparaciones de periodos (series y mapas) **la dejan fuera**. En el Parque
    Nacional de Sierra Nevada (MODIS Terra, temporadas de octubre a mayo desde 2000-01), el 27 de diciembre de 2026, la
    temporada 2026-27 daba 2,5 días y convertía una tendencia de -1,36 días por año en una de -1,60.
  - **Una temporada que corta el periodo**, aunque ya haya terminado: un periodo de 2000-10-01 a 2024-12-31 solo tiene los
    3 primeros meses de la temporada 2024-25. Se deja fuera del mismo modo, con un aviso que dice en qué día acabar (o
    empezar) el periodo. En el Parque Nacional de Aigüestortes i Estany de Sant Maurici (MODIS Terra, de octubre a mayo) esos
    meses tienen 33 días de nieve, frente a los 156 de la temporada completa, y contados como una temporada daban una
    tendencia de -1,37 días por año en vez de -1,16 sin ellos (-1,22 con el periodo hasta 2025-05-31, que tiene la temporada
    completa). Al principio, un periodo desde 2001-01-01 solo tiene 5 de los 8 meses
    de 2000-01, y su tendencia era de -0,83 (p = 0,20) en vez de -1,10 (p = 0,05) sin esa temporada. Si el periodo no
    tiene ninguna temporada completa, el mapa de una comparación lo dice: para comparar solo unos meses, da una temporada
    con esos meses.
  - **El primer y el último año cortados por el periodo**: sin temporada, una serie anual de 2000-10-01 a 2025-05-31
    tiene 3 meses de 2000 y 5 de 2025, y una que acaba hoy tiene solo una parte de este año. Se dejan fuera de los
    análisis en todas las métricas: ver [Años incompletos](#años-incompletos).
  - Los mismos avisos que la SCF de su sensor: umbrales fijados en Sierra Nevada y, en Landsat y Sentinel-2, la sombra
    con el SRTM.
- **Referencias**: [Macander et al. (2015)](https://doi.org/10.1016/j.rse.2015.02.028), con Landsat;
  [Hammond et al. (2018)](https://doi.org/10.1002/joc.5674) y [Gascoin et al. (2015)](https://doi.org/10.5194/hess-19-2337-2015),
  con MODIS; [Gascoin et al. (2019)](https://doi.org/10.5194/essd-11-493-2019), con Sentinel-2.

```python
# días de nieve de cada temporada (octubre a mayo) en el Parque Nacional de Sierra Nevada, con MODIS
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Modis', '2000-10-01', '2025-05-31', step='annual', metric='days',
               season=['10-01', '05-31'])
# mapa de la media de días de nieve por temporada, con Landsat
mo.map_layer({'wdpa_id': 389011}, 'SCD', 'Landsat', '2013-10-01', '2025-05-31', metric='days',
             season=['10-01', '05-31'])
# días de nieve de cada mes de la temporada 2021-22, con Sentinel-2
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Sentinel-2', '2021-10-01', '2022-05-31', step='monthly', metric='days')
# cada día de febrero de 2022 con imagen de MODIS: la parte de los píxeles sin nubes con nieve (gráfico de barras)
mo.time_series({'wdpa_id': 389011}, 'SCD', 'Modis', '2022-02-01', '2022-02-28', step='daily', metric='days',
               chart='dias_nieve.png')
```

### SMOD: día de deshielo

- **Qué mide**: el día del año (1 = 1 de enero) en que cada píxel se queda sin nieve: el de la primera imagen sin nubes
  y sin nieve después de la última con nieve, en la temporada de cada año. Es lo que la literatura llama *snow melt-out
  day* (SMOD) o fecha de desaparición de la nieve.
- **En MonitorEO**: con Sentinel-2 (20 m, desde 2017), con Landsat (30 m, desde 1984) y con MODIS Terra (MOD10A1, desde
  2000) y Aqua (MYD10A1, desde julio de 2002), de 500 m. Sale de las mismas imágenes que la SCF de su sensor (nieve =
  100, sin nieve = 0), con sus reglas, su corrección de las sombras del relieve (en Landsat y Sentinel-2, la reflectancia
  TOA por encima de 1500 m; MODIS no la necesita, ve la nieve en sombra como al sol) y sus filtros fijos:

  SMOD = día de la primera imagen sin nieve después de la última imagen con nieve de la temporada

  La temporada es, si no se da otra, del 1 de enero al 31 de agosto (`season=['01-01', '08-31']`): desde el 1 de enero,
  para ver el deshielo de la media montaña (febrero, marzo), y hasta el 31 de agosto, para que la primera nevada del
  otoño no pase por la última de la primavera. Un píxel sin nieve en toda la temporada toma el día de su primera imagen
  sin nubes (la nieve se fue antes, o no la hubo); uno cuya nieve no se va en la temporada queda sin dato. Su métrica es
  siempre `melt` (`metric='melt'`; «Día de deshielo» en QGIS y en la app de Earth Engine, que la ponen solos).
- **Cómo se lee**: un valor por año (o por temporada de cada año). Series y tendencias, con el paso anual
  (`step='annual'`); mapas, de un periodo (`temporal='period'`: la media del día de cada año) o de cada año
  (`temporal='annual'`, con cualquier métrica entre años). Los pasos mensual, de 16 días y diario no tienen sentido y se
  rechazan. La tendencia (pendiente de Sen) sale en días por año: negativa, el deshielo se adelanta. Una temporada que
  cruza el año (`['10-01', '07-31']`) cuenta los días desde el 1 de enero de su primavera (los de antes, 0 o negativos)
  y pertenece al año en que empieza.
- **Cuidado**:
  - Una temporada sin su final (no ha terminado, o la corta el final del periodo) tiene el día de la nieve vista hasta
    entonces: con la temporada de octubre a agosto, el periodo hasta 2024-12-31 daba a 2024-25 el día 364 en Aigüestortes, y
    2023-24 tuvo el día 145. Se deja fuera de las tendencias, las anomalías, la recuperación y las comparaciones, con un
    aviso.
  - Es el día de una imagen: puede llegar hasta los días que hay entre dos imágenes sin nubes después del deshielo real
    (Sentinel-2, 5; Landsat, 8 a 16; más con nubes). MODIS, con una imagen al día, lo sigue mejor, pero con píxeles de
    500 m.
  - Una nevada tardía (mayo, junio) retrasa el deshielo hasta que esa nieve se va: es lo que mide.
  - Comprobado con Sentinel-2 en 315 puntos de borreguil de Sierra Nevada (muestras de B. P. Cazorla, inéditas), de
    2017 a 2025, con la temporada desde el 1 de marzo, frente al deshielo calculado con otras reglas de nieve (SCL 11, o
    NDSI > 0,4 con NIR > 0,11) y otras nubes (s2cloudless): el mismo día en el 40 % de los casos, a 10 días o menos en
    el 73 %, y unos 5 días antes de mediana (una imagen de Sentinel-2). La correlación es de 0,88 entre todos los
    valores, de 0,80 entre las anomalías de cada año dentro de cada punto y de 0,97 entre las medianas de los años.
  - Los mismos avisos que la SCF de su sensor: umbrales fijados en Sierra Nevada y, en Landsat y Sentinel-2, la sombra
    con el SRTM.
- **Referencias**: [Barrou Dumont et al. (2025)](https://doi.org/10.5194/tc-19-2407-2025), el SMOD de 38 años con
  Landsat, SPOT y Sentinel-2 en los Alpes y los Pirineos; [Dietz et al. (2012)](https://doi.org/10.3390/rs4082432), el fin
  de la nieve con MODIS; [Gascoin et al. (2019)](https://doi.org/10.5194/essd-11-493-2019), la nieve de Sentinel-2.

```python
# día de deshielo de cada año en el Parque Nacional de Sierra Nevada, con Sentinel-2
mo.time_series({'wdpa_id': 389011}, 'SMOD', 'Sentinel-2', '2017-01-01', '2025-12-31', step='annual', metric='melt')
# su tendencia de 1985 a 2025, con Landsat (días por año)
mo.trend_table({'wdpa_id': 389011}, 'SMOD', 'Landsat', '1985-01-01', '2025-12-31', metric='melt')
# mapa del día de deshielo medio de 2017 a 2025
mo.map_layer({'wdpa_id': 389011}, 'SMOD', 'Sentinel-2', '2017-01-01', '2025-12-31', metric='melt')
```

### ET y LE: evapotranspiración y calor latente

- **Qué miden**: la ET, el agua que pasa del suelo y las plantas a la atmósfera (evaporación y transpiración), en
  kg/m² cada 8 días (1 kg/m² es 1 mm de agua); el LE, la energía que se gasta en ello (J/m²/día).
- **En MonitorEO**: el producto MOD16 de MODIS (500 m, sumas de 8 días), que la estima con la ecuación de
  Penman-Monteith a partir de datos de MODIS y meteorológicos ([Mu et al., 2011](https://doi.org/10.1016/j.rse.2011.02.019)):
  desde 2000 su versión con huecos rellenos, MOD16A2GF.061 ([Running et al., 2021](https://doi.org/10.5067/MODIS/MOD16A2GF.061)),
  que se hace una vez al año, hasta su última imagen (diciembre del año pasado), y después el producto de 8 días
  MOD16A2.061 ([Running et al., 2021](https://doi.org/10.5067/MODIS/MOD16A2.061)), que en Earth Engine empieza en 2021.
  Hasta noviembre de 2026 MonitorEO usaba solo MOD16A2.061, así que no tenía ET ni LE antes de 2021.
- **Cómo se lee**: cada valor de la ET es el total de los 8 días de su imagen (5 o 6 en la última del año), y cada valor
  del LE, una media por día; la media mensual de una serie es la media de esos valores, no el total del mes.
- **El total de un mes o de un año** es la métrica `sum`, en kg/m² (mm de agua) para la ET y J/m² para el LE. Cada imagen
  da a un mes o a un año los días que comparten, como si sus días fueran iguales, así que un mes tiene el total de sus
  propios días, sean cuales sean las imágenes que empiezan en él, y los 12 meses suman el año. El LE se multiplica por
  los días de cada imagen. No hay suma por día (`step='daily'`): una imagen es de 8 días.
- **Nubes**: la ET y el LE no tienen filtro de nubes, en ninguna métrica, porque sus huecos bajo las nubes ya están
  rellenos. Hasta diciembre de 2026 MonitorEO quitaba esos valores rellenos: la ET de 2019 en el Parque Nacional de los
  Picos de Europa era de 467 mm, y es de 611 mm con todas sus imágenes. Las nubes son más frecuentes cuando la ET es
  baja, así que la media anual también era demasiado alta (un 10 % allí, de media de 2001 a 2025).
- **El último año es provisional**: MOD16A2.061 aún no tiene sus huecos rellenos. De 2022 a 2025 su media anual se
  apartó de la de MOD16A2GF.061 entre un 0 y un 5 % en Picos de Europa y en Sierra Bermeja, y la de un mes hasta un 13 %:
  un aviso lo dice.
- **Cuidado**: es un modelo, no una medida, con 500 m de píxel: su incertidumbre crece a escalas finas.

### LST: temperatura de la superficie

- **Qué mide**: la temperatura de la «piel» del terreno (suelo, copas, roca, tejados), en °C, a partir de la radiación
  térmica que emite. **No es la temperatura del aire**: a pleno sol, un suelo desnudo puede estar muchos grados por
  encima ([Li et al., 2013](https://doi.org/10.1016/j.rse.2012.12.008)).
- **En MonitorEO**:
  - **MODIS** (MOD11A1 de Terra y MYD11A1 de Aqua, diarios, 1 km): la temperatura diurna, con el algoritmo de ventana
    partida ([Wan y Dozier, 1996](https://doi.org/10.1109/36.508406); [Wan, 2014](https://doi.org/10.1016/j.rse.2013.08.027)).
    Terra pasa por la mañana y Aqua a primera hora de la tarde: sus valores no son comparables entre sí.
  - **Landsat**: la temperatura de superficie de la Colección 2 ([Cook et al., 2014](https://doi.org/10.3390/rs61111244)),
    servida a 30 m pero medida con píxeles térmicos de 60 a 120 m según el satélite.
- **Cuidado**: solo hay dato con cielo despejado, así que las series tienen huecos y se inclinan hacia los días sin
  nubes. La hora de paso, la pendiente y la orientación (laderas al sol o a la sombra) la cambian mucho.
- **Qué píxeles de MODIS se conservan** (filtro `clouds`, de día y de noche, Terra y Aqua): aquellos cuyo indicador de
  calidad (`QC_Day`, `QC_Night`) dice que el error de la temperatura es de 1 °C o menos: bits 0-1 = 0 (buena calidad), o bits
  0-1 = 1 (otra calidad) con bits 6-7 = 0. Los demás no tienen dato, **también con cielo despejado**.
  - Hasta el paquete 0.3.170 solo se conservaban los primeros. En terreno seco y desnudo la emisividad es menos segura, así que
    el indicador casi nunca es 0 aunque la temperatura sea buena: en un rectángulo alrededor de Tabernas (Almería), los veranos
    de 2003 a 2024 tenían datos en el 7 % del área (36,6 °C, Terra de día), y ahora en toda (40,5 °C). En El Ejido la cobertura
    pasa del 39 al 87 %. En Ordesa y Picos de Europa no cambia nada, y en Sierra Nevada la media sube 0,5 °C. **No mezcles
    valores calculados antes y después de este cambio.**
  - Los píxeles nuevos se compararon con los buenos del mismo día, frente a Landsat 8 y 9 (mismo píxel, 7 zonas de España,
    2014-2024: +0,2 ± 0,1 °C) y frente a la temperatura del aire de 86 estaciones (de 0 a +0,3 °C, de día y de noche).
  - Los píxeles con un error declarado de hasta 2 °C siguen fuera. Llenarían más días, pero tienen nubes más a menudo y son más
    fríos: en verano, frente a Landsat, 1,4 °C en Ordesa y 0,8 °C en Picos de Europa.
  - **Límites**: las 7 zonas son elegidas y muy distintas; Landsat solo puede comprobar la pasada matinal de Terra; en los sitios
    más secos casi ningún píxel es de buena calidad, así que allí la comparación descansa en unos pocos; y nada de esto demuestra
    que las tendencias sean mejores. En invierno, sobre invernaderos y montañas, sigue habiendo pocos días: mira la cobertura.
  - `quality: {"clouds": false}` conserva todos los valores del producto, también los peores. Los errores del producto los
    describen [Wan (2014)](https://doi.org/10.1016/j.rse.2013.08.027) y [Duan et al. (2019)](https://doi.org/10.1016/j.rse.2019.02.020).
- **Nieve**: la LST de MODIS (de día y de noche) deja fuera por defecto los píxeles con nieve ese día, como la de
  Landsat: aquellos en que el producto diario de nieve del mismo satélite (MOD10A1 de Terra, MYD10A1 de Aqua) tiene un
  NDSI_Snow_Cover de 35 o más. `quality: {"snow": false}` los conserva (para estudiar la propia nieve).
- **Tendencias anuales**: un valor anual es la media de las imágenes despejadas del año, que en la montaña son sobre
  todo de verano; `trend_table` con `deseasonalize: true` da a cada mes el mismo peso (ver Tendencias estacionales).
- **La hora de las imágenes de MODIS**: la superficie se calienta y se enfría varios grados en pocas horas, así que la LST
  de dos años solo se puede comparar si el satélite pasa a la misma hora. A Terra y Aqua ya no les queda combustible para
  mantener la suya. En los veranos del sur de la península ibérica (hora solar local, bandas `Day_view_time` y
  `Night_view_time`):

  | | Estable hasta | Hora hasta entonces | Verano de 2026 | Cambio falso de día | Cambio falso de noche |
  |---|---|---|---|---|---|
  | Terra (MOD11A1) | 2021 | 11:00 y 22:00 | 9:15 y 20:20 | enfriamiento | calentamiento |
  | Aqua (MYD11A1) | 2022 | 13:05 y 2:05 | 15:05 y 4:00 | depende del sitio | enfriamiento |

  Una tendencia, una comparación de periodos o una anomalía de `LST` o `LST_NIGHT` que pasa de esos años da un aviso en
  todas las herramientas. Acaba el periodo en 2021 (Terra) o 2022 (Aqua), o mira la hora de tu sitio y tu estación:
  `time_series(region, collection='MODIS/061/MOD11A1', band='Night_view_time', band_scale=0.1, unit='h', ...)`. No se
  aplica ninguna corrección: haría falta el ciclo diario de cada cubierta
  ([Julien y Sobrino, 2021](https://doi.org/10.3390/rs13050925); [Wilson et al., 2023](https://doi.org/10.1117/12.2680308)).
  La frecuencia de nubes de MODIS da su propio aviso: ver [CF](#hora-de-las-nubes).
- **La hora de las imágenes de Landsat**: Landsat 8 y 9 mantienen su hora (hacia las 10:11, hora solar local, en el
  ecuador), pero Landsat 5 fue a la deriva toda su vida ([Zhang y Roy, 2016](https://doi.org/10.1016/j.rse.2016.08.022)) y
  Landsat 7 lo está desde su última maniobra, en 2017 ([Qiu et al., 2021](https://doi.org/10.1016/j.srs.2021.100026)). A su
  hora la superficie se está calentando, así que una imagen más temprana es más fría. Minutos antes que Landsat 8 (medianas de 18
  sitios, de 65° N a 45° S, medidas con MonitorEO en diciembre de 2026; los sitios difieren en unos 5 minutos; por debajo de 0, después):

  | | 1984–1994 | 1995 | 1996 | 1997 | 1998–2003 | 2004–2011 | 2012–2019 | 2020 | 2021 | 2022 | 2023 |
  |---|---|---|---|---|---|---|---|---|---|---|---|
  | Landsat 5 | 29–42 | 54 | 46 | 29 | 20–24 | 7–18 | – | – | – | – | – |
  | Landsat 7 | – | – | – | – | 7–12 | 6–11 | de −3 a 11 | 29 | 57 | 92 | 129 |

  Una tendencia, una comparación de periodos o las anomalías de la `LST` de Landsat avisan cuando las horas medias de dos
  periodos difieren en 15 minutos o más, cuando las horas de un periodo se mueven otro tanto a lo largo de su tendencia lineal, o
  cuando dos de sus años difieren en 25 (las tres son convenciones). Cuánto pesa: en los
  veranos de 2020 a 2023, en que los dos satélites vieron los mismos sitios a horas distintas, la LST de Landsat 7 quedó por
  debajo de la de Landsat 8 entre 4,4 y 10,2 °C en Tabernas (Almería) y entre 1,7 y 6,6 °C en los invernaderos de El Ejido. Con los
  veranos de 2014 a 2023 son unos 5 y 3 °C por hora, una cifra aproximada: también de 2014 a 2018, casi a la misma hora, los dos
  satélites difirieron hasta en 2,6 °C en Tabernas. Así, los 36 minutos que hay entre 1985–1994 y 2015–2024 pueden explicar
  unos 2 o 3 de los 5,2 °C que parecen haberse calentado los veranos de Tabernas. El resto tampoco es un calentamiento
  demostrado: los sensores son otros y solo hay imágenes con cielo despejado. No se aplica ninguna corrección, porque
  depende de la cubierta, la estación y el tiempo. Qué hacer:
  - compara el cambio con el de una zona de control cercana **de la misma cubierta**: las dos tuvieron las mismas horas, así
    que la diferencia entre sus cambios pierde casi todo el sesgo. Con otra cubierta (invernaderos frente a suelo desnudo)
    no, porque cada una se calienta a su ritmo;
  - o usa solo los años desde 2013, con Landsat 8 y 9: una serie corta, pero sin este sesgo. **Empezar en 2000 no basta**: hasta
    2024 las horas se mueven todavía unos 21 minutos, casi tan deprisa como desde 1997.

  El efecto de la deriva en las tendencias de la LST de Landsat lo describen
  [Gök et al. (2024)](https://doi.org/10.5194/tc-18-5259-2024).

- **De noche** (`LST_NIGHT`): la temperatura de la superficie de la noche, para ver el aire frío que se acumula en
  valles y hondonadas (inversiones) y los refugios fríos de la montaña:
  - sensor `Modis`: MOD11A1 (Terra, hacia las 22:00 de hora solar local hasta 2021) y MYD11A1 (Aqua, hacia las
    2:00 hasta 2022; después, otras horas: ver **La hora de las imágenes de MODIS**, arriba), banda `LST_Night_1km`, 1 km,
    desde 2000, con el filtro de calidad de **Qué píxeles de MODIS se conservan**, arriba (su banda `QC_Night`);
  - sensor `ECOSTRESS`: ECO_L2T_LSTE v002 (`NASA/ECOSTRESS/L2T_LSTE/V2`, [Hook y Hulley, 2022](https://doi.org/10.5067/ECOSTRESS/ECO_L2T_LSTE.002);
    [Hulley et al., 2022](https://doi.org/10.1109/TGRS.2021.3079879)), 70 m, desde el 2018-07-09, desde la Estación
    Espacial Internacional, que pasa por un lugar a una hora distinta cada vez: solo sus imágenes de entre las 22 h y
    las 4 h de hora solar local (la hora de la imagen más la longitud del centro de su tesela / 15), de noche todo el
    año en latitudes medias, sin nubes ni agua (sus bandas `cloud` y `water`). Sus imágenes de día son demasiado pocas
    para series (en Sierra Nevada, de 2 a 8 al año), así que no tiene LST de día. Unas pocas noches al mes: pasos
    mensuales o anuales.

### ALBEDO

- **Qué mide**: la fracción de la radiación solar que refleja la superficie, de 0 (la absorbe toda) a 1 (la refleja
  toda): la nieve fresca pasa de 0,8 y un bosque oscuro ronda 0,1. Menos albedo es más energía absorbida, por ejemplo
  cuando la nieve se funde o tras un incendio.
- **En MonitorEO**:
  - **MODIS** (MCD43A3, 500 m): la media del albedo de onda corta con luz directa (*black-sky*) y con luz difusa
    (*white-sky*), de un modelo de cómo refleja la superficie en cada dirección
    ([Schaaf et al., 2002](https://doi.org/10.1016/S0034-4257(02)00091-3)). Conserva las inversiones completas (calidad 0) y las de
    magnitud (calidad 1, con pocas observaciones despejadas para el modelo completo), que son las de la nieve y los
    inviernos nubosos: con solo las primeras, faltaba casi todo el albedo de la nieve (hasta el paquete 0.3.98).
  - **Landsat**: la conversión de las bandas al albedo de onda corta de [Liang (2001)](https://doi.org/10.1016/S0034-4257(00)00205-4).
  - **Sentinel-2** (20 m): la conversión de [Bonafoni y Sekertekin (2020)](https://doi.org/10.1109/LGRS.2020.2967085),
    0,2266·B2 + 0,1236·B3 + 0,1573·B4 + 0,3417·B8 + 0,1170·B11 + 0,0338·B12 (reflectancia de superficie): cada peso es
    la parte de la radiación solar en superficie que cae en el intervalo de longitudes de onda de su banda. Su píxel es
    de 20 m porque B11 y B12 son de 20 m. Antes de la versión 0.3.67 del plugin de QGIS y de la app de Earth Engine
    (0.3.77 del paquete) se usaban unos pesos sin referencia, sobre todo de las bandas visibles y del borde rojo, que
    daban menos albedo a la vegetación: no compares valores de antes y de después.
- **Cuidado**: los de Landsat y Sentinel-2 suponen que la superficie refleja igual en todas direcciones, y en laderas la
  iluminación cambia el valor.
- **No mezcles el albedo de sensores distintos**, ni juntes ni empalmes sus series. Medias de los años con
  datos de los dos entre 2000 y 2026 (26 veranos, de junio a agosto, y 23 o 24 periodos de noviembre y diciembre), en dos
  municipios de Almería con MonitorEO:

  | Municipio | Landsat, verano | MODIS, verano | Landsat, nov.–dic. | MODIS, nov.–dic. |
  |---|---|---|---|---|
  | El Ejido (sobre todo invernaderos) | 0,332 | 0,242 | 0,218 | 0,235 |
  | Tabernas (sobre todo semidesierto) | 0,160 | 0,151 | 0,126 | 0,133 |

  La diferencia grande es la de los invernaderos en verano, y no viene de ver píxeles distintos: en el verano de 2020, en los
  píxeles que ven los dos, era 0,33 y 0,25. También difieren sus tendencias: en El Ejido el Landsat no tiene
  tendencia (−0,0002 al año; p = 0,72) y el MODIS baja 0,0006 al año (p = 0,02). Una parte de ese desacuerdo es del filtro de
  aerosoles, que solo tienen Landsat 8 y 9: sin él, el Landsat también tiende a bajar (−0,0008 al año; p = 0,05). Ninguna de las dos
  series es la verdadera por ello: da las dos, di con qué sensor y qué filtros, y no concluyas de una sola. La causa de la
  diferencia de nivel no está probada aquí; una candidata es que MODIS modela cómo refleja la superficie en cada dirección y
  Landsat toma por albedo lo que refleja hacia el satélite.
- **Con invernaderos, la temporada decide lo que mides.** En el Campo de Dalías los agricultores suelen blanquear las cubiertas
  con cal en verano y quitarla a finales de agosto, y el albedo de la zona pasa de 0,35 en verano a 0,20 en invierno
  ([Campra et al., 2008](https://doi.org/10.1029/2008JD009912), con la conversión de Liang sobre las reflectancias de
  MODIS, 2001–2005, solo en la llanura de los invernaderos). El producto de albedo de MODIS, el de MonitorEO, apenas cambia con la
  temporada en la tabla de arriba, y no se sabe aquí por qué. Un cambio del albedo de verano puede ser
  de las fechas o de la práctica del encalado, no de la superficie de invernaderos. En El Ejido, el MODIS de noviembre y
  diciembre sube (0,0020 al año; p = 0,02 con la autocorrelación) mientras el de verano baja. Elige una temporada que no cruce el final
  de agosto, compara siempre la misma y di cuál es.
- **El filtro de aerosoles deja huecos en el mapa.** En el verano de 2026 el 3,3 % de El Ejido no tiene datos con los filtros, y el
  1,0 % sin el de aerosoles. Los píxeles que quita del todo no son allí los más claros: su albedo medio es 0,15, frente a 0,32
  del resto (según WorldCover, pasto, agua, zona construida y suelo desnudo, sobre todo junto a la costa y a la ciudad). Compara el
  resultado con `--no-aerosols` ([Filtros por píxel](#filtros-por-píxel)), pero sin el filtro tampoco es siempre mejor: sobre los
  invernaderos de plástico, la reflectancia de Landsat 8 se desviaba más donde su banda marca mucho aerosol
  ([Aguilar et al., 2020](https://doi.org/10.3390/rs12122015)).
- **Colores**: del azul oscuro (poco) al amarillo (mucho), la rampa *cividis*
  ([Nuñez et al., 2018](https://doi.org/10.1371/journal.pone.0199239)), que se lee igual sin distinguir el rojo del verde y no acaba en
  blanco. Más albedo no es mejor ni peor, así que sus cambios van de morado (menos) a naranja (más).

### ARSL: profundidad óptica de aerosoles

- **Qué mide**: cuánto atenúan la luz las partículas en suspensión en la atmósfera (polvo, humo, contaminación, sal
  marina), a 550 nm y sin unidades: valores bajos, atmósfera limpia; altos, episodios de polvo o humo de incendios.
- **En MonitorEO**: `Optical_Depth_055` del producto MCD19A2 de MODIS, del algoritmo MAIAC (1 km, en cada pasada de
  Terra y Aqua) ([Lyapustin et al., 2018](https://doi.org/10.5194/amt-11-5741-2018)).
- **Cuidado**: es la columna de toda la atmósfera, no la calidad del aire a ras de suelo, y no hay dato bajo las nubes.
- **Pueden faltar episodios de polvo o humo densos.** La máscara de nubes de MAIAC puede tomarlos por nube: el contraste
  de brillo de un penacho compite con el de una nube, y la prueba específica del polvo solo se aplica en las regiones donde
  es habitual ([Lyapustin et al., 2018](https://doi.org/10.5194/amt-11-5741-2018)); en incendios, parte de los píxeles
  de humo despejados se descartan así ([Ye et al., 2022](https://doi.org/10.3390/rs14236113)). El 15 y el 16 de marzo de
  2022, con la gran calima sobre la península, no hay ningún dato alrededor de Sierra Nevada (también pudo haber nubes).
  La falta de datos no es al azar, así que la media y el máximo pueden quedar **por debajo** de los reales. MonitorEO
  **avisa**, en las series, los días del año, las anomalías y las tendencias, de los pasos con imágenes que no tienen datos,
  o los tienen en pocos píxeles (menos de la mitad que el mejor paso de la serie: el mar nunca tiene datos). Los mapas y
  las estadísticas de un periodo no avisan: mira antes la serie diaria.
- **La cobertura de un mes no lo dice todo**: en marzo de 2022, el 90 % de los píxeles de esa zona tiene algún dato en
  el mes, aunque falten los días del polvo. Para buscar episodios usa el paso `daily`.
- **Un complemento**: el polvo del reanálisis MERRA-2, `NASA/GSFC/MERRA/aer/2`, banda `DUEXTTAU` (espesor óptico del
  polvo a 550 nm, sin unidades, cada hora desde 1980 y sin huecos por nubes), como
  [datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id). Sus píxeles son de 0,5° × 0,625° (unos 55 km): sirve
  para saber **qué días** hubo polvo sobre una comarca, no dónde. No es del todo independiente, porque asimila, entre
  otros, aerosoles de MODIS ([Randles et al., 2017](https://doi.org/10.1175/JCLI-D-16-0609.1);
  [GMAO, 2015](https://doi.org/10.5067/KLICLTZ8EM9D)). En la línea de órdenes:

  ```bash
  monitoreo series --collection NASA/GSFC/MERRA/aer/2 --band DUEXTTAU --region '{"bbox": [-3.8, 36.95, -3.0, 37.35]}' \
    --start 2022-03-08 --end 2022-03-24 --step daily
  ```

- **Cada pasada, una vez.** En algunos meses (mayo a diciembre de 2003, enero a abril de 2008, enero a junio de 2022 y
  agosto de 2023, y unas pocas teselas de abril de 2003 y febrero de 2004) la colección de Earth Engine tiene dos
  producciones de las mismas imágenes. MonitorEO usa solo la más reciente de cada día y tesela, y `n_images` cuenta solo
  las teselas de la región. Hasta el paquete 0.3.164 entraban las dos: la media de marzo de 2022 en esa zona era 0,088 y
  ahora es 0,094.
- **Colores**: más aerosol no es mejor ni peor, así que sus cambios van de morado (menos) a naranja (más), no de rojo a
  verde.

### NBR y RBR: incendios

El NBR, (NIR − SWIR2) / (NIR + SWIR2), baja mucho tras un incendio: la vegetación quemada refleja menos infrarrojo
cercano y más infrarrojo de onda corta. Su diferencia entre antes y después del fuego (dNBR), el RBR y el RdNBR miden
la severidad: ver [Severidad de incendios](#severidad-de-incendios-dnbr) y, para el RdNBR,
[el apartado siguiente](#rdnbr-dnbr-relativo-incendios).

### RdNBR: dNBR relativo (incendios)

- **Qué mide**: la severidad de un incendio **en relación con la vegetación que había antes**, es decir, qué parte de
  ella mató el fuego, no cuánta. El dNBR mide un cambio absoluto: un fuego que mata todo un matorral ralo da un dNBR
  menor que uno que mata la mitad de un bosque denso, así que con unos mismos umbrales el primero sale como severidad
  baja o moderada. El RdNBR divide el dNBR por la raíz del NBR de antes, de modo que la muerte de toda la vegetación da
  severidad alta tanto si había poca como si había mucha. Por eso funciona mejor en **paisajes heterogéneos** (bosque,
  matorral y pasto en un mismo incendio) y permite **comparar incendios** de lugares y años distintos con los mismos
  umbrales ([Miller y Thode, 2007](https://doi.org/10.1016/j.rse.2006.12.006)). En el artículo, sus clases acertaron
  más que las del dNBR en la severidad alta, igual en la moderada y algo menos en las de sin cambio y baja, con una
  precisión global parecida (59,9 % con el RdNBR y 58,7 % con el dNBR). El dNBR dice cuánta vegetación murió; el
  RdNBR, qué proporción de la que había: los autores proponen usar los dos.
- **Fórmula** (Miller y Thode, 2007):

  RdNBR = dNBR / √|NBR antes|, con dNBR = NBR antes − NBR después

  El NBR, (NIR − SWIR2) / (NIR + SWIR2), de cada periodo es la métrica (`metric`, la mediana por defecto) de sus
  imágenes con los filtros por píxel. |NBR antes| vale al menos 0,001, como en
  [Howe et al. (2022)](https://doi.org/10.3390/rs14205249), para no dividir por cero donde el NBR de antes es 0.
- **En MonitorEO**: la variable `RdNBR`, con el NBR de:
  - **Sentinel-2** (desde el 28-3-2017): bandas B8A y B12, 20 m, como el dNBR y el RBR (ver
    [El NBR de Sentinel-2](#el-nbr-de-sentinel-2-b8a-y-b12)). Howe et al. (2022) compararon el RdNBR de Sentinel-2,
    con B8, y el de Landsat 8 en el oeste de Norteamérica, y los umbrales de sus clases salieron parecidos a los del
    artículo.
  - **Landsat** (desde 1984; Landsat 5, 7 hasta mayo de 2003, 8 y 9): NIR y SWIR2, 30 m (las bandas 4 y 7 del Landsat
    TM del artículo).
  - **MODIS** (sensor `Modis`, 500 m): bandas 2 (NIR, 841-876 nm) y 7 (SWIR, 2105-2155 nm) de la reflectancia de
    superficie diaria de Terra (`MODIS/061/MOD09GA`, desde el 24-2-2000, la de por defecto) o de Aqua
    (`MODIS/061/MYD09GA`, desde el 4-7-2002, con `collection`), el NBR de MODIS de
    [Veraverbeke et al. (2010)](https://doi.org/10.1016/j.rse.2010.05.029), con los filtros por píxel de su banda
    `state_1km` (nubes y sus sombras, agua, nieve y aerosoles).

  Compara dos periodos, así que solo lo calcula `burn_severity` con `index="RdNBR"` (ver
  [RdNBR en la severidad de incendios](#rdnbr-dnbr-relativo-miller-y-thode-2007)): las series, mapas y tendencias de
  un periodo lo rechazan, como el RBR.
- **Cómo se lee**: no tiene unidades ni límites fijos. Positivo, menos vegetación que antes (quemado); en torno a 0,
  sin cambio; negativo, más vegetación que antes (rebrote). En la app de Earth Engine, la capa del RdNBR continuo va
  de −1,2 a 1,2, del verde (rebrote) al rojo (quemado). Sus **clases de severidad** son las del artículo (su tabla 4): el RdNBR que predice su
  regresión sobre el índice de severidad medido en campo (CBI, de 0 a 3) en 741 parcelas de 14 incendios, en los
  límites de las clases del CBI. El artículo multiplica el NBR por 1000; MonitorEO no, así que sus umbrales son los del
  artículo divididos por 1000:

| Clase | En las herramientas | CBI medido en campo | RdNBR en MonitorEO | RdNBR en el artículo (× 1000) | Color |
|---|---|---|---|---|---|
| Sin cambio | Unchanged | 0 a 0,1 | < 0,069 | < 69 | `#0ae042` |
| Severidad baja | Low severity | 0,1 a 1,24 | 0,069 a 0,316 | 69 a 315 | `#fff70b` |
| Severidad moderada | Moderate severity | 1,25 a 2,24 | 0,316 a 0,641 | 316 a 640 | `#ff641b` |
| Severidad alta | High severity | 2,25 a 3 | ≥ 0,641 | ≥ 641 | `#a41fd6` |

  El artículo dibuja sus clases en grises; MonitorEO usa los colores de UN-SPIDER de las clases del dNBR del mismo
  nombre (no quemado, severidad baja, moderada-alta y alta), para que los mapas de los dos índices se lean igual. Un
  píxel **ha cambiado** (de severidad baja a alta) con un RdNBR ≥ 0,069.
- **Cuidado**:
  - **«Sin cambio» no es «no quemado»**: un año después del incendio, la zona no se distinguía de antes, lo que no
    siempre quiere decir que no ardiera (tabla 2 del artículo): un fuego de superficie de muy baja severidad del que la
    vegetación ya se ha recuperado puede quedar en esta clase.
  - **Las clases se calibraron** con Landsat TM (30 m) y parcelas de campo de 14 incendios (2002 a 2004) de la Sierra
    Nevada de California, sobre todo en bosques de coníferas y de encinas (también pino piñonero y artemisa), con el CBI medido en campo un año después del incendio (la
    **evaluación extendida**). Para usarlas, el **periodo después** debe ser de **un año después del incendio, en la
    misma época del año que el periodo antes** (incendio en agosto de 2023: antes, de mayo a agosto de 2023; después,
    de mayo a agosto de 2024). Con un periodo justo después del incendio (evaluación inicial), o en otros ecosistemas y
    con otros sensores, los umbrales pueden ser otros: contrasta las clases con datos de campo.
  - **Con MODIS (500 m), las clases son aproximadas**: un píxel de 500 m mezcla tierra quemada y sin quemar, así que su
    RdNBR es menos extremo, las hectáreas de cada clase son aproximadas y los incendios pequeños se pierden. Sirve para
    incendios grandes, o donde las nubes dejan pocas imágenes de Landsat o Sentinel-2 (MODIS da una cada día).
  - Donde había **poca vegetación antes** (NBR antes cercano a 0: roca, suelo desnudo), un dNBR pequeño da un
    RdNBR grande. El propio artículo advierte de este efecto: míralo con cuidado en esas zonas.
- **Diferencias con el artículo**, como en el dNBR y el RBR de MonitorEO:
  - en la escala del dNBR, **sin el factor 1000** (un RdNBR de 0,641 aquí es 641 allí);
  - **sin el offset** del artículo, la media del dNBR de una zona sin quemar de fuera del incendio, que este resta para
    corregir las diferencias de lluvia entre años;
  - |NBR antes| de al menos 0,001 (Howe et al., 2022);
  - cada periodo es la métrica (la mediana) de sus imágenes, no una sola imagen de cada fecha como en el artículo;
  - cada píxel se clasifica por sí solo, mientras que el artículo promedió 3×3 píxeles de Landsat (90 m, el tamaño de
    sus parcelas de campo) antes de ajustar sus umbrales, así que los mapas de MonitorEO tienen más ruido en los bordes
    de las clases.
- **Referencias**:
  - Miller, J. D., y Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative
    version of the delta Normalized Burn Ratio (dNBR). *Remote Sensing of Environment*, 109(1), 66–80.
    https://doi.org/10.1016/j.rse.2006.12.006
  - Howe, A. A., Parks, S. A., Harvey, B. J., Saberi, S. J., Lutz, J. A., y Yocom, L. L. (2022). Comparing Sentinel-2
    and Landsat 8 for burn severity mapping in Western North America. *Remote Sensing*, 14(20), 5249.
    https://doi.org/10.3390/rs14205249
  - Veraverbeke, S., Lhermitte, S., Verstraeten, W. W., y Goossens, R. (2010). The temporal dimension of differenced
    Normalized Burn Ratio (dNBR) fire/burn severity studies: The case of the large 2007 Peloponnese wildfires in
    Greece. *Remote Sensing of Environment*, 114(11), 2548–2563. https://doi.org/10.1016/j.rse.2010.05.029 (el NBR
    de MODIS)

### BURNDATE: fecha de quema

- **Qué mide**: cuándo ardió cada píxel: el día del año (1 = 1 de enero) de la primera detección de la quema, de un
  producto mensual de superficie quemada, banda `BurnDate`.
- **En MonitorEO**: sensor `Modis`, con dos colecciones: MODIS MCD64A1 v6.1 (Terra y Aqua, 500 m, desde noviembre de
  2000; [Giglio et al., 2018](https://doi.org/10.1016/j.rse.2018.08.005)), la primera, o
  `collection='ESA/CCI/FireCCI/5_1'`, FireCCI51 del proyecto Fire_cci de la Climate Change Initiative de la ESA (MODIS
  Terra a 250 m, 2001-2020; [Lizundia-Loiola et al., 2020](https://doi.org/10.1016/j.rse.2019.111493)). Solo los
  píxeles quemados tienen valor: los no quemados (0) y las marcas (no observado, no combustible, agua) no tienen datos.
- **Su única métrica es `min`**: el primer día en que ardió el píxel en el periodo. Da un periodo dentro de un año (un
  año, una estación): el día del año es de su propio año, y un píxel puede volver a arder otro año. Un mapa muestra la
  superficie quemada coloreada por su fecha; una serie mensual, el día medio de los píxeles quemados de cada mes (sin
  valor donde no ardió nada).
- **Cómo se lee**: el incendio de Sierra Bermeja (Málaga), que empezó el 8 de septiembre de 2021 (día 251), da una
  mediana del día 253 en MCD64A1; el de Coín y Mijas del 30 de agosto de 2012 (día 243), 244 en MCD64A1 y 248 en
  FireCCI51.
- **Cuidado**: el día tiene una incertidumbre de unos días (el producto la da, pero MonitorEO no la usa), y los
  incendios pequeños (pocos píxeles de 250 o 500 m) pueden no verse. Para la severidad de un incendio, la severidad de
  los incendios (dNBR, RBR, RdNBR).

### ELEVATION y SLOPE: elevación y pendiente

La orientación del mismo MDE, `ASPECT`, tiene su propia sección: [ASPECT: orientación](#aspect-orientación).

La elevación (m) y la pendiente (grados: 0 es llano y 90, vertical) del modelo digital de elevaciones **Copernicus DEM
GLO-30** (`COPERNICUS/DEM/GLO30_2024_1`), hecho con el radar de los satélites TanDEM-X entre 2011 y 2015, con píxeles
de 30 m. La pendiente es la de `ee.Terrain.slope`; en píxeles más del doble de grandes que los de los datos, es la
media de las pendientes de sus píxeles de 30 m.

- Sensor `Copernicus`. Son **capas fijas, sin fechas**: tienen mapa, GeoTIFF y estadísticas de la región, pero no series
  temporales, tendencias ni comparación de periodos. No hacen falta `start` ni `end`, y el periodo, la métrica y los
  filtros por píxel no se aplican. En la app de Earth Engine y en QGIS esas opciones salen en gris.
- **Cuidado**: es un modelo de superficie, así que da la altura de las copas de los árboles y de los edificios, no la
  del suelo. En España, el MDT del IGN (LiDAR) da la del terreno, pero no está en el catálogo de Earth Engine.

```python
# Elevación y pendiente del Parque Nacional de Sierra Nevada
mo.region_stats({'wdpa_id': 389011}, 'ELEVATION', 'Copernicus')     # media, desviación, CV, mínimo, percentiles y máximo
mo.download_image({'wdpa_id': 389011}, 'SLOPE', 'Copernicus', path='pendiente.tif')
```

### ASPECT: orientación

Hacia dónde mira cada ladera, en grados en el sentido de las agujas del reloj desde el norte (0 y 360 norte, 90 este,
180 sur, 270 oeste), del mismo Copernicus DEM GLO-30 (30 m), con `ee.Terrain.aspect` (el gradiente de los cuatro
vecinos de cada píxel, [Zevenbergen y Thorne, 1987](https://doi.org/10.1002/esp.3290120107)).

- Sensor `Copernicus`; una **capa fija, sin fechas**, como la elevación y la pendiente.
- Los **píxeles llanos** (pendiente 0: lagos, el mar, algunas llanuras) no tienen orientación, así que no tienen datos.
- Es un ángulo: 359 y 1 son los dos el norte. Como condición de **solo los píxeles donde** (`where`), un `min` mayor
  que el `max` cruza el norte: `{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}` deja las
  laderas que miran al norte; `min` 135 y `max` 225, las que miran al sur.
- En píxeles más del doble de grandes que los de los datos (p. ej. 1 km), la **media circular** de sus píxeles de 30 m
  (el ángulo de la media de sus senos y cosenos), no su media: la media de 350 y 10 es 0, no 180.
- **Cuidado**: las estadísticas de una región (media, percentiles) son las de los números, no circulares: para comparar
  las caras norte y sur, filtra la región con `where` (o haz zonas) en lugar de promediar la orientación.

```python
# El NDVI de verano de las caras norte del Parque Nacional de Sierra Nevada
norte = [{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}]
mo.region_stats({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2022-06-01', '2022-08-31', where=norte)
```

### TWI: índice topográfico de humedad

- **Qué mide**: lo húmedo que tiende a estar el suelo solo por el relieve
  ([Beven y Kirkby, 1979](https://doi.org/10.1080/02626667909491834)): alto en los fondos de valle y los llanos, donde se
  junta el agua de las laderas de arriba, y bajo en las crestas y las pendientes fuertes. Es la posición de cada píxel en
  el relieve, no la humedad de una fecha (para esa, la humedad del suelo, `SOILM`, de TerraClimate, o el LSWI).
- **En MonitorEO**: `TWI = ln(a / tan β)` de **MERIT Hydro** v1.0.1 (`MERIT/Hydro/v1_0_1`,
  [Yamazaki et al., 2019](https://doi.org/10.1029/2019WR024873)), la hidrografía del MDE MERIT a 3 segundos de arco (unos
  90 m):
  - `a` es el área drenada aguas arriba de cada píxel (la banda `upa`, de las direcciones de flujo únicas, D8, de MERIT
    Hydro) por metro de curva de nivel: al menos el área del propio píxel, dividida por la raíz cuadrada de su área
    ([Marthews et al., 2015](https://doi.org/10.5194/hess-19-91-2015));
  - `β` es la pendiente de la elevación corregida hidrológicamente (la banda `elv`), con `ee.Terrain.slope`, como la
    [pendiente](#elevation-y-slope-elevación-y-pendiente)
    ([Zevenbergen y Thorne, 1987](https://doi.org/10.1002/esp.3290120107)), y `tan β` es al menos 0,001 en los llanos,
    para no dividir por cero (Marthews et al., 2015);
  - se calcula en la malla de MERIT Hydro; en píxeles más del doble de grandes, es la media del TWI de sus píxeles de
    90 m (la media de los logaritmos, no el logaritmo de la media).
- **Cómo leerlo**: no tiene unidades; va de unos 3,5 a 30, y la mayor parte de la tierra está entre 5 y 15. Los ríos y
  los lagos se conservan y dan los valores más altos. D8 lleva toda el agua de un píxel a un solo vecino, así que da
  valores más bajos en las laderas que los índices de direcciones de flujo múltiples: compara el TWI con el de este mismo
  método. Con píxeles de 90 m, describe laderas y valles, no una parcela.
- Sensor `MERIT Hydro`. Es una **capa fija, sin fechas**, como la elevación: mapa, GeoTIFF y estadísticas de la región,
  y también condiciones de `where` (solo los fondos de valle húmedos: `{'variable': 'TWI', 'sensor': 'MERIT Hydro',
  'min': 10}`) y franjas de los [gradientes](#gradientes-franjas-de-altitud-y-perfiles), pero no series temporales,
  tendencias ni comparación de periodos. No hacen falta `start` ni `end`, y el periodo, la métrica y los filtros por
  píxel no se aplican.
- **Licencia**: MERIT Hydro tiene licencia CC BY-NC 4.0 u ODbL 1.0; los créditos de los resultados lo dicen.

```python
# El índice topográfico de humedad del Parque Nacional de Sierra Nevada, y el NDVI solo en sus fondos de valle húmedos
mo.region_stats({'wdpa_id': 389011}, 'TWI', 'MERIT Hydro')
mo.map_layer({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31',
             where=[{'variable': 'TWI', 'sensor': 'MERIT Hydro', 'min': 10}])
```

- **Referencias**:
  - Beven, K. J., y Kirkby, M. J. (1979). A physically based, variable contributing area model of basin hydrology.
    *Hydrological Sciences Bulletin*, 24(1), 43–69. https://doi.org/10.1080/02626667909491834
  - Marthews, T. R., Dadson, S. J., Lehner, B., Abele, S., y Gedney, N. (2015). High-resolution global topographic
    index values for use in large-scale hydrological modelling. *Hydrology and Earth System Sciences*, 19(1), 91–104.
    https://doi.org/10.5194/hess-19-91-2015
  - Yamazaki, D., Ikeshima, D., Sosa, J., Bates, P. D., Allen, G. H., y Pavelsky, T. M. (2019). MERIT Hydro: A
    high-resolution global hydrography map based on latest topography dataset. *Water Resources Research*, 55(6),
    5053–5073. https://doi.org/10.1029/2019WR024873
  - Zevenbergen, L. W., y Thorne, C. R. (1987). Quantitative analysis of land surface topography. *Earth Surface
    Processes and Landforms*, 12(1), 47–56. https://doi.org/10.1002/esp.3290120107


### CANOPY_HEIGHT y TREE_COVER: altura del dosel y cobertura arbórea

- **Qué miden**: la estructura del dosel forestal, como capas fijas, sin fechas (como la elevación):
  - `CANOPY_HEIGHT` (sensor `ETH`): la altura de la parte alta del dosel en 2020, en metros, a 10 m, de la ETH de
    Zúrich ([Lang et al., 2023](https://doi.org/10.1038/s41559-023-02206-6)): la estima un modelo de aprendizaje
    profundo a partir de las imágenes de Sentinel-2 de 2020, entrenado con las alturas del lidar GEDI (una imagen del
    GEE Community Catalog, `users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1`; su desviación típica es
    `users/nlang/ETH_GlobalCanopyHeightSD_2020_10m_v1`). Es una estimación, no una medida: sus errores crecen con la
    altura de los árboles y en pendientes fuertes, y no ve los claros más pequeños que su píxel.
  - `TREE_COVER` (sensor `Hansen`): el % de cada píxel de 30 m cubierto por la copa de la vegetación de más de 5 m en
    2000, a partir de Landsat, del Global Forest Change v1.13 (2000-2025)
    ([Hansen et al., 2013](https://doi.org/10.1126/science.1244693); banda `treecover2000` de
    `UMD/hansen/global_forest_change_2025_v1_13`). Es la cobertura de 2000: las pérdidas desde entonces están en su
    banda `lossyear` (1 a 25 para 2001 a 2025), que se puede calcular con `image` y `band`.
- **Cómo usarlas**: mapas, GeoTIFF y estadísticas de una región; zonas de `region_stats` (p. ej., la tendencia del
  NDVI por clases de cobertura arbórea) y condiciones de `where` (solo el bosque: `{'variable': 'TREE_COVER',
  'sensor': 'Hansen', 'min': 50}`; solo los rodales altos: `{'variable': 'CANOPY_HEIGHT', 'sensor': 'ETH', 'min':
  10}`). Sin series temporales, tendencias ni comparación de periodos; no hacen falta `start` ni `end`, y no se
  aplican el periodo, la métrica ni los filtros de píxeles. En píxeles de más del doble que los de los datos, la media
  de sus píxeles.
- **Licencia**: las dos son CC BY 4.0; lo dicen los créditos de los resultados.

```python
# La altura del dosel del Parque Nacional de la Sierra de las Nieves, y el NDVI solo donde la cobertura arbórea
# pasaba del 50 %
mo.region_stats({'wdpa_id': 555700945}, 'CANOPY_HEIGHT', 'ETH')
mo.map_layer({'wdpa_id': 555700945}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31',
             where=[{'variable': 'TREE_COVER', 'sensor': 'Hansen', 'min': 50}])
```

- **Referencias**:
  - Lang, N., Jetz, W., Schindler, K., & Wegner, J. D. (2023). A high-resolution canopy height model of the Earth.
    *Nature Ecology & Evolution*, 7(11), 1778–1789. https://doi.org/10.1038/s41559-023-02206-6
  - Hansen, M. C., Potapov, P. V., Moore, R., Hancher, M., Turubanova, S. A., Tyukavina, A., et al. (2013).
    High-resolution global maps of 21st-century forest cover change. *Science*, 342(6160), 850–853.
    https://doi.org/10.1126/science.1244693
### CF: frecuencia de nubes

- **Qué mide**: con qué frecuencia hay nubes sobre cada píxel: de todas las veces que el satélite lo vio en el periodo,
  el porcentaje en que tenía nubes, de 0 a 100 %. Es una variable del hábitat: las nubes reducen la radiación y la
  evaporación y aportan agua (nieblas), y su frecuencia explica la distribución de bosques de niebla y de muchas especies
  ([Wilson y Jetz, 2016](https://doi.org/10.1371/journal.pbio.1002415)).
- **En MonitorEO**: cada imagen vale 100 donde sus marcas de nubes dicen nube y 0 donde dicen despejado, y la frecuencia
  es su **media** (su única métrica). MODIS (`MOD09GA` de Terra y `MYD09GA` de Aqua, diario, 1 km): bits 0-1 de
  `state_1km` nuboso o mixto, como Wilson y Jetz. Sentinel-2: Cloud Score+ por debajo de 0,6 (el umbral del filtro de
  nubes de MonitorEO). Landsat: `QA_PIXEL` nube o confianza de nube media o alta. Las sombras de nubes no cuentan. No
  tiene filtros por píxel: las nubes son lo que mide.
- **Cómo leerla**: MODIS, que pasa cada día (Terra por la mañana, Aqua por la tarde), da el clima de nubes; Sentinel-2 y
  Landsat, cada 5 a 16 días, solo la nubosidad a la hora en que pasan.
- <a id="hora-de-las-nubes"></a>**La hora de Terra y Aqua**: las nubes tienen un ciclo diario, así que su frecuencia a las 9 h no es la de
  las 11 h. Terra pasa antes cada año desde 2022, y Aqua más tarde desde 2023 (ver [La hora de las imágenes de
  MODIS](#lst-temperatura-de-la-superficie)). La deriva de otros satélites ha dado tendencias falsas de las nubes
  ([Devasthale et al., 2012](https://doi.org/10.5194/amt-5-267-2012); [Norris y Evan, 2015](https://doi.org/10.1175/JTECH-D-14-00058.1)),
  y la de Aqua ya lo hace con otra propiedad de las nubes, el número de sus gotas, probablemente porque el sol y la vista
  tienen otros ángulos a su nueva hora ([Liu et al., 2026](https://doi.org/10.1029/2025GL120318)). Por eso una tendencia, una comparación de periodos o las anomalías de la CF de MODIS que pasan de 2021
  (Terra) o 2022 (Aqua) dan un aviso en todas las herramientas.
  - **El sentido del cambio falso depende del sitio.** De junio a septiembre de 2003–2021, cuando ambos mantenían su hora,
    Aqua (hacia las 13 h) vio 15 puntos menos de nubes que Terra (hacia las 11 h) en la costa de Lima, 7 más en Sierra
    Nevada, 9 más en torno a Manaos y lo mismo (menos de 1 punto) en La Gomera y Doñana. Que la CF sea igual a esas dos horas no dice que
    también lo sea a las 9 o a las 15 h.
  - **Qué hacer**: termina el periodo en 2021 (Terra) o 2022 (Aqua) y compara los dos satélites. Un cambio que solo está en los años
    posteriores, o solo en uno de ellos, no prueba un cambio del clima. No se aplica ninguna corrección.
  - **Ejemplo**: Sierra Nevada (36,90–37,25° N, 3,60–2,60° O), de junio a septiembre. En los años que mantuvieron su hora los dos
    satélites coinciden: la CF baja 0,19 puntos al año con Terra (2001–2021, p = 0,24) y 0,17 con Aqua (2003–2022, p = 0,35), sin que
    ninguna sea significativa. Hasta 2026 ya no coinciden: Terra baja 0,20 (p = 0,03; 0,06 si cada año depende del anterior) y Aqua
    0,05 (p = 0,75). En 2026 Aqua vio 15,9 puntos más que Terra, la mayor diferencia de los 24 años (de 1,3 a 12,0 en 2003–2021).
    Encaja con el cambio de hora, pero no lo prueba: cinco años más también bajan por sí solos un valor p.
- **Colores**: más nubes no es mejor ni peor, así que los cambios de la CF van de morado (menos) a naranja (más), no de rojo a verde.

### Clima: precipitación, temperatura y balance de agua

No son imágenes de satélite, sino modelos e interpolaciones de clima, con píxeles de 1 a 11 km: el clima de una región,
no de una parcela. No tienen filtros por píxel.

- **ERA5-Land** (`ERA5-Land`): reanálisis de ECMWF a 0,1° (unos 11 km), mensual desde 1950 hasta hace unos meses
  ([Muñoz-Sabater et al., 2021](https://doi.org/10.5194/essd-13-4349-2021)): `PRECIP` (mm de cada mes) y `TMEAN`,
  `TMIN` y `TMAX` (°C del aire a 2 m).
- **TerraClimate** (`TerraClimate`): clima y balance de agua mensual a unos 4,6 km, 1958-2024
  ([Abatzoglou et al., 2018](https://doi.org/10.1038/sdata.2017.191)): `PRECIP`, `TMIN`, `TMAX`, `PET`
  (evapotranspiración de referencia), `AET` (real), `CWD` (déficit hídrico climático, PET - AET), `SOILM` (humedad del
  suelo, mm) y `VPD` (déficit de presión de vapor, kPa).
- **CHIRPS v3** (`CHIRPS`): precipitación diaria a 0,05° (unos 5,5 km) desde 1981, de satélite y pluviómetros, solo
  entre 60°S y 60°N ([Funk et al., 2015](https://doi.org/10.1038/sdata.2015.66)).
- **Totales**: la precipitación de un año es la métrica `sum` de sus imágenes (`step='annual', metric='sum'`); en un
  mapa, la media de los totales anuales es `temporal='annual', metric='sum', interannual='mean'`. La suma de valores
  mensuales o diarios es un total, así que su unidad es `mm` (no `mm/month`).
- **Sumas incompletas**: cuando los datos empiezan o acaban dentro de un año (o temporada, o mes), o este no ha terminado,
  su suma tiene solo una parte de sus días y parece la de un año seco: un aviso la nombra, y las tendencias, las
  comparaciones de periodos, las anomalías estandarizadas y la recuperación la dejan fuera. Con TerraClimate, que acaba en diciembre de 2024, la suma de octubre de 2024 a
  mayo de 2025 tiene 3 de sus 8 meses. Lo mismo con la primera y la última temporada, mes o 16 días cuando el periodo
  empieza o acaba dentro (no con una imagen por año, ni si solo falta el final del mes de una imagen mensual: su valor está
  completo): el aviso dice en qué día empezarlo o acabarlo. Los [días de nieve](#scd-días-de-nieve) siguen la misma regla.
- <a id="años-incompletos"></a>**Años incompletos**: sin temporada, un periodo que acaba el 31 de marzo hace un «año» de enero a marzo. Es otra
  estación, no otro clima: en Aigüestortes la temperatura media del aire de 2025 hasta marzo es de -2,0 °C, y la del año entero de
  5,0 °C. Ese año, y el que no ha terminado, se deja fuera de las tendencias, las anomalías, la recuperación, los cambios de LandTrendr y las
  comparaciones por años **en todas las métricas**, también en las medias (temperatura, NDVI, SCF), con un aviso. Una suma o los días de nieve no
  admiten ni un día menos; una media conserva el año si le faltan menos de 5 días, como en las medias mensuales de la OMM
  ([WMO-No. 1203](https://www.ncei.noaa.gov/pub/data/normals/WMO/Guidelines%20for%20the%20Calculation%20of%20Climate%20Normals.WMO%20No1203_en.pdf), 4.4.1; el valor de un
  año al que le falta un mes tampoco se calcula, 4.3.3). El primer año de los datos (MODIS empieza en febrero de 2000) sigue la regla de [los
  huecos](#los-huecos-dentro-de-una-colección): una media lo conserva si tiene al menos el 80 % de sus días. Un solo año no cambia: sus
  días se eligen a propósito. Para usar los meses que ya hay de este año, da una temporada con esos meses, que compara los mismos de cada año.
  En una **serie temporal** el valor se queda, marcado: las gráficas lo pintan como un **rombo hueco** (o una barra
  hueca) con una nota que dice que no se compare, y su fila del CSV lleva `partial` 1 (la columna solo sale si la tiene
  algún paso; el CSV exportado a Google Drive no la lleva: su aviso nombra los pasos). P. ej. el total anual de la evapotranspiración del año en curso, que parece una caída porque le faltan
  los últimos meses.
- <a id="temporadas-incompletas"></a>**Temporadas incompletas**: lo mismo con la primera y la última temporada cuando el periodo las corta, o cuando la
  temporada no ha terminado: con una temporada de mayo a septiembre, un periodo que acaba el 31 de mayo solo tiene el mayo de ese año, cuyo NDVI o
  temperatura no es el de la temporada. Se deja fuera **en todas las métricas**, con un aviso que dice en qué día empezar o acabar el periodo.
  Una media conserva la temporada si le faltan menos de 5 días y tiene al menos el 80 % de ellos, y con una imagen al mes (ERA5-Land, TerraClimate) necesita las de todos sus meses; una suma, los días de nieve y el [día de
  deshielo](#smod-día-de-deshielo) tienen su propia regla, más arriba. Una sola temporada no cambia. Los meses y los 16 días de una media no tienen esta regla.
- **Sumas con filtros por píxel**: la suma de una variable con [filtros por píxel](#filtros-por-píxel) (p. ej. el NDVI de
  MODIS) solo suma las imágenes que dejan en cada píxel, así que un año nublado parece un año bajo. En una serie temporal,
  un paso cuyos píxeles conservan de media menos del 95 % de sus imágenes tiene un aviso, un rombo hueco en las gráficas y `partial` 1 en su fila
  y en el CSV; las anomalías estandarizadas, la recuperación, las tendencias y las comparaciones lo dejan fuera, y sus mapas lo
  hacen en cada píxel. El mapa de una suma, y la comparación de las sumas de dos periodos
  enteros (`temporal='period'`), solo tienen un aviso. El 95 % es una convención de MonitorEO. Usa la media, que
  no crece con el número de imágenes, o quita los filtros si las imágenes son buenas sin ellos.

```python
mo.time_series({'wdpa_id': 389011}, 'PRECIP', 'ERA5-Land', '1991-01-01', '2020-12-31', step='annual', metric='sum')
```

### PDSI y SPEI: índices de sequía

Dos índices mensuales de sequía, sin unidad: **0 es lo normal, negativo más seco y positivo más húmedo** que lo
habitual en el lugar y la época. Son datos de clima para una región, no para una parcela, y no tienen filtros de
píxeles.

- **PDSI** (`PDSI`, sensor `TerraClimate`): el índice de severidad de sequía de Palmer (Palmer, 1965, *Meteorological
  drought*, Research Paper 45 del U.S. Weather Bureau) de TerraClimate, 1958-2024, unos 4,6 km
  ([Abatzoglou et al., 2018](https://doi.org/10.1038/sdata.2017.191)): el balance de agua del suelo del mes y de los
  anteriores. De −1 a −2 sequía leve, de −2 a −3 moderada, de −3 a −4 severa y por debajo de −4 extrema.
- **SPEI** (`SPEI1`, `SPEI3`, `SPEI6`, `SPEI12`, sensor `SPEIbase`): el índice estandarizado de
  precipitación-evapotranspiración ([Vicente-Serrano et al., 2010](https://doi.org/10.1175/2009JCLI2909.1)) de SPEIbase
  v2.11 del CSIC, 1901-2024, 0,5° (unos 55 km), con la evapotranspiración de referencia de Penman-Monteith FAO-56
  ([Beguería et al., 2014](https://doi.org/10.1002/joc.3887); datos:
  [Beguería et al., 2024](https://doi.org/10.20350/digitalCSIC/16497), licencia CC BY 4.0): la precipitación menos la
  evapotranspiración de referencia de los últimos 1, 3, 6 o 12 meses, estandarizada (un número de desviaciones
  típicas). Por debajo de −1 seco, de −1,5 muy seco, de −2 extremadamente seco. Las escalas cortas siguen al suelo y la
  vegetación; las largas, a los ríos, embalses y acuíferos. Cada escala es una variable, como las bioclimáticas, para
  poder mapearla, filtrar con ella y compararla con las demás.
- **Cuidado**: el píxel del SPEI es de 55 km: una zona de estudio pequeña toma el valor del píxel en que cae. La página
  de SPEIbase v2.11 del catálogo de Earth Engine pide citar los datos como SPEIbase v2.10 (su DOI), y así lo hace
  MonitorEO.

```python
# La sequía de 2022 en la península ibérica: el SPEI de 3 meses y el PDSI de cada mes
iberia = {'bbox': [-9.0, 37.0, -1.0, 42.5]}
mo.time_series(iberia, 'SPEI3', 'SPEIbase', '2022-01-01', '2023-12-31', step='monthly')
mo.time_series(iberia, 'PDSI', 'TerraClimate', '2022-01-01', '2023-12-31', step='monthly')
```

### BIO01 a BIO19: variables bioclimáticas de WorldClim

Las 19 variables bioclimáticas de WorldClim 1.4 ([Hijmans et al., 2005](https://doi.org/10.1002/joc.1276), licencia CC
BY-SA 4.0): el clima de 1960-1990, interpolado de estaciones meteorológicas a unos 1 km. Son **capas fijas, sin fechas**
(como la elevación), sensor `WorldClim`:

| Variable | Qué es | Unidad |
|---|---|---|
| `BIO01` | Temperatura media anual | °C |
| `BIO02` | Oscilación diurna media | °C |
| `BIO03` | Isotermalidad (BIO02 / BIO07 × 100) | % |
| `BIO04` | Estacionalidad de la temperatura (desviación típica) | °C |
| `BIO05` | Temperatura máxima del mes más cálido | °C |
| `BIO06` | Temperatura mínima del mes más frío | °C |
| `BIO07` | Oscilación anual de la temperatura | °C |
| `BIO08` | Temperatura media del trimestre más húmedo | °C |
| `BIO09` | Temperatura media del trimestre más seco | °C |
| `BIO10` | Temperatura media del trimestre más cálido | °C |
| `BIO11` | Temperatura media del trimestre más frío | °C |
| `BIO12` | Precipitación anual | mm |
| `BIO13` | Precipitación del mes más húmedo | mm |
| `BIO14` | Precipitación del mes más seco | mm |
| `BIO15` | Estacionalidad de la precipitación (coeficiente de variación) | % |
| `BIO16` | Precipitación del trimestre más húmedo | mm |
| `BIO17` | Precipitación del trimestre más seco | mm |
| `BIO18` | Precipitación del trimestre más cálido | mm |
| `BIO19` | Precipitación del trimestre más frío | mm |

### ECOREGION y BIOME: ecorregiones y biomas

Las ecorregiones y los biomas de **RESOLVE Ecoregions 2017**
([Dinerstein et al., 2017](https://doi.org/10.1093/biosci/bix014), licencia CC BY 4.0): 846 ecorregiones terrestres y
la Roca y hielo, en 14 biomas. Son las variables del tema **Ecosistemas** (*Ecosystems*), sensor `RESOLVE`, y son
**capas categóricas**: sus valores son **códigos de clases**, no cantidades, el `ECO_ID` de la ecorregión de cada píxel
(`ECOREGION`) y el `BIOME_NUM` de su bioma (`BIOME`). Son capas fijas, sin fechas, como la elevación.

- **Cómo se hacen**: MonitorEO rasteriza los polígonos de `RESOLVE/ECOREGIONS/2017`, el `ECO_ID` del polígono de cada
  píxel (los píxeles fuera de todos, como el mar y los grandes lagos, no tienen datos), y el bioma de cada píxel sale de
  su `ECO_ID` con la tabla de clases de MonitorEO, así que las dos capas tienen los mismos límites. Su píxel nominal es
  de **1 km**, el de las descargas y las estadísticas por defecto; los mapas se rasterizan a su propio píxel, lo que no
  hace los límites más precisos. En píxeles más del doble de grandes, cada píxel es la **clase mayoritaria** (la moda)
  de sus píxeles de 1 km.
- **Los códigos nunca se interpolan ni se promedian**: un valor entre dos clases no es una clase. `resample` solo
  admite `auto` o `nearest`, y `aggregate`, `auto`, `mode` o `none`.
- **Roca y hielo** (`ECO_ID` 0) es el **bioma 99**, un código de MonitorEO, como en las ecorregiones terrestres de WWF de
  2001: en los datos tiene el `BIOME_NUM` 11, el de la tundra, con `BIOME_NAME` N/A, y se juntaría con ella.
- **El bioma de cada ecorregión es el de los datos**, tal cual: p. ej. la `ECO_ID` 316, *Godavari-Krishna mangroves*,
  está en el bioma 13, desiertos y matorrales xerófilos. Los datos tienen 58 ecorregiones en el bioma 7 y 102 en el 13
  (la tabla 1 del artículo dice 57 y 103).
- **Nombres y colores**: los nombres de las ecorregiones son los de RESOLVE, en inglés; los de los biomas, también en
  español. Los colores son los de RESOLVE (los de 8 ecorregiones, como los corrige el ejemplo del conjunto de datos en
  el catálogo de Earth Engine).
- **No confundir con las regiones**: `{'ecoregion_id': 793}` y `{'biome_id': 12}` son el polígono sobre el que se calcula
  ([Regiones](#regiones), [Biomas](#biomas)); `ECOREGION` y `BIOME`, la clase de cada píxel.

| Código | Bioma (`BIOME_NAME`) | En español |
|---|---|---|
| 1 | Tropical & Subtropical Moist Broadleaf Forests | Bosques húmedos tropicales y subtropicales de hoja ancha |
| 2 | Tropical & Subtropical Dry Broadleaf Forests | Bosques secos tropicales y subtropicales de hoja ancha |
| 3 | Tropical & Subtropical Coniferous Forests | Bosques de coníferas tropicales y subtropicales |
| 4 | Temperate Broadleaf & Mixed Forests | Bosques templados de hoja ancha y mixtos |
| 5 | Temperate Conifer Forests | Bosques templados de coníferas |
| 6 | Boreal Forests/Taiga | Bosques boreales y taiga |
| 7 | Tropical & Subtropical Grasslands, Savannas & Shrublands | Pastizales, sabanas y matorrales tropicales y subtropicales |
| 8 | Temperate Grasslands, Savannas & Shrublands | Pastizales, sabanas y matorrales templados |
| 9 | Flooded Grasslands & Savannas | Pastizales y sabanas inundables |
| 10 | Montane Grasslands & Shrublands | Pastizales y matorrales de montaña |
| 11 | Tundra | Tundra |
| 12 | Mediterranean Forests, Woodlands & Scrub | Bosques, bosques abiertos y matorrales mediterráneos |
| 13 | Deserts & Xeric Shrublands | Desiertos y matorrales xerófilos |
| 14 | Mangroves | Manglares |
| 99 | Rock and Ice | Roca y hielo |

Qué se hace con ellas:

- **Mapas** con el color de cada clase y la **leyenda** de las clases de la región, no una escala de colores: `map_layer`
  da `classes` (`[{value, label, color}]`, p. ej. *12 Mediterranean Forests, Woodlands & Scrub*) y `min`, `max` y
  `palette` vacíos; las figuras y los mapas de geemap dibujan esa leyenda.
- **GeoTIFF de códigos**: su banda tiene el código de la clase de cada píxel (float32, NoData −9999), y su README da el
  código, el nombre y el color de cada clase del fichero (también sus metadatos, en `classes`). No tienen unidad, ni
  siquiera `1`: como los valores de bandera de las convenciones CF, lo que es cada código lo dicen sus clases.
- **La clase mayoritaria de una región**: el estadístico de `region_stats` es la moda (`mode`, por defecto, con
  `mode_label`, su código y su nombre) y el número de píxeles (`count`); la media o los percentiles de unos códigos no
  significan nada, y dan un error.
- **La superficie de cada clase**: `area_by_class` con la variable y el sensor, sin cortes ni tendencia
  ([Superficie por clase](#superficie-por-clase)): las ecorregiones con su bioma, y las hectáreas de cada bioma.
- **Zonas por clase**: los estadísticos de otra variable en cada ecorregión o bioma, con `zones={'variable': 'BIOME',
  'sensor': 'RESOLVE'}`, sin cortes ([Gradientes](#gradientes-franjas-de-altitud-y-perfiles)).
- **Solo algunas clases**: una condición de `where` con `classes` (las clases que se quedan) o `exclude` (las que se
  quitan), p. ej. `{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}`
  ([Filtrar el área de estudio](#filtrar-el-área-de-estudio)).
- **Sus clases**, sin Earth Engine: `list_classes` da el código, el nombre y el color de cada una (de las ecorregiones,
  también su bioma, `group` y `group_name`), y las busca por las palabras de su código, su nombre o su bioma, en inglés
  o en español, con o sin tildes (`text='Iberian'` encuentra las ecorregiones ibéricas, no las siberianas).
  `describe_variable` da las clases de `BIOME` y dice cómo listar las 847 de `ECOREGION`.
- **No tienen** series temporales, tendencias, comparaciones de periodos, animaciones, color verdadero ni perfiles a lo
  largo de una línea (la media de unos códigos en un tramo no es una clase).

```python
# Los biomas del Parque Nacional de Sierra Nevada, las hectáreas de cada ecorregión y la mediana del NDVI de cada bioma
# de España
mo.map_layer({'wdpa_id': 389011}, 'BIOME', 'RESOLVE')
mo.area_by_class({'wdpa_id': 389011}, 'ECOREGION', 'RESOLVE')
mo.region_stats({'country': 'ESP'}, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p50'],
                zones={'variable': 'BIOME', 'sensor': 'RESOLVE'})
mo.list_classes('ECOREGION', 'RESOLVE', text='Iberian')
```

| Herramienta | Sus clases |
|---|---|
| Python, servidor MCP | `list_classes('BIOME', lang='es')`, `list_classes('ECOREGION', text='Iberian')` |
| Línea de órdenes | `monitoreo classes BIOME --lang es`, `monitoreo classes ECOREGION --text Iberian` |
| R | `mo_classes("BIOME", lang = "es")`, `mo_classes("ECOREGION", text = "Iberian")` |
| Asistente | pídelo: *"¿Qué ecorregiones ibéricas hay?"* |
| QGIS | el botón **Classes…** de **Only the pixels where**; tema **Ecosystems** |
| App de Earth Engine | **buscar una clase por su nombre**, en **Solo los píxeles donde**; tema **Ecosistemas** |

## Datos de Earth Engine por su ID

Además de las variables de su catálogo, MonitorEO calcula **cualquier imagen o colección de imágenes de Earth Engine**
que se indique por su ID, la ruta de su *asset*: el texto entre las comillas de `ee.Image('...')` o
`ee.ImageCollection('...')` en la página del conjunto de datos, como `IDAHO_EPSCOR/TERRACLIMATE` (también vale la
llamada entera, copiada de la página). Puede ser un conjunto de datos del
[catálogo de datos de Earth Engine](https://developers.google.com/earth-engine/datasets), del
[catálogo de la comunidad de GEE](#catálogo-de-la-comunidad-de-gee) o un *asset* de un proyecto que tu cuenta pueda
leer. Se calculan con las mismas herramientas y opciones que las variables (región, periodo, temporada, paso, métrica,
estadístico, `where`), con estos argumentos en lugar de `variable` y `sensor`:

| Argumento | Qué es |
|---|---|
| `collection` | El ID de una colección de imágenes **con fechas**. Sus imágenes se agregan en el tiempo como las de una variable (paso, métrica, agregación temporal, temporada): series temporales, mapas, estadísticas, GeoTIFF, tendencias y comparaciones de periodos. Una imagen, o una colección de teselas sin fechas, indicada como `collection` da un error que dice que se indique como `image`. |
| `image` | El ID de una **imagen fija**, sin fechas, o de una colección de teselas sin fechas (un MDE en trozos), que se unen en un mosaico. Como la [elevación](#elevation-y-slope-elevación-y-pendiente), tiene mapas, sus estadísticas y GeoTIFF, pero no series temporales, tendencias ni comparaciones, ni periodo ni métrica. |
| `band` | La banda que se calcula, y es obligatoria: una (`'pr'`), o varias combinadas en cada píxel con `band_reducer` (una lista, `['aet', 'def']`, o un texto con comas, `'aet, def'`). Solo se usan las imágenes que la tienen (con varias bandas, las que las tienen todas): algunas colecciones cambian de bandas de una imagen a otra (Sentinel-1, `COPERNICUS/S1_GRD`, tiene `VV` y `VH` o `HH` y `HV`), y `describe_asset` añade las de su ficha que no tiene su primera imagen. |
| `band_reducer` | Con varias bandas, cómo se combinan en un valor en cada píxel: `sum` (su suma) o `mean` (su media). Es obligatorio con dos bandas o más, y un error con una. Ver [Varias bandas: su suma o su media](#varias-bandas-su-suma-o-su-media). |
| `band_scale`, `band_offset` | Muchos conjuntos de datos guardan sus valores como enteros: el valor es el guardado × `band_scale` + `band_offset` (p. ej. `band_scale=0.1` para una temperatura guardada en décimas de grado). Sin ellos, los valores tal como están guardados. Con varias bandas, se aplican a cada banda antes de combinarlas. |
| `unit` | La unidad de los valores (después de `band_scale` y `band_offset`), en [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/): `mm`, `mm month-1`, `degC`, `m`, `kg m-2`, `W m-2` o `1` (adimensional). Sin ella (o vacía), los resultados no tienen unidad. `unitless`, `dimensionless`, `fraction` e `index` (en mayúsculas o no) son `1`, y las grafías de las fichas del catálogo de datos de Earth Engine se traducen a UDUNITS: `C` y `°C` son `degC`, `deg` y `°` son `degree`, `W/m^2` es `W m-2`, `mm/d` es `mm day-1`. El código de una variable del catálogo (`NDVI`) no es una unidad: da un error. Con varias bandas, la de cada banda, que es la de su suma o su media. |
| `terrain` | Solo con `image` y una banda: la pendiente (`slope`) o la orientación (`aspect`) de la banda (de un MDE), en grados sea cual sea la unidad de la banda: la unidad del resultado es `degree`. No indiques `unit`, o indica `degree`: cualquier otra, como los `m` de la elevación que da `describe_asset` en sus `arguments`, da un error. No está en QGIS ni en la app de Earth Engine. |
| `categorical` | Solo con `image` y una banda: sus valores son **códigos de clase** (un mapa de usos del suelo, p. ej. `image='ESA/WorldCover/v200'`, `band='Map'`), no cantidades. Nunca se interpolan (vecino más próximo) ni se promedian: en píxeles más del doble de grandes que los de la imagen, cada píxel recibe la clase mayoritaria (moda) de sus píxeles, como las [capas categóricas](#ecoregion-y-biome-ecorregiones-y-biomas) del catálogo. Sin `band_scale`, `band_offset`, `unit` ni `terrain`; `resample` solo `auto` o `nearest`, `aggregate` solo `auto`, `mode` o `none`. Su estadístico en una región (`region_stats`) es `mode` (por defecto) o `count`, sin los nombres de las clases, y no tiene perfil a lo largo de una línea (`transect`). En una receta, `categorical: true` en la variable; en la línea de comandos, `--categorical`. Los GeoTIFF son float32 como los demás, con los códigos exactos. No está en QGIS ni en la app de Earth Engine. |

Con `variable`, `collection` mantiene su significado: una de las colecciones de esa variable en el catálogo (ver
[Sensores](#sensores)). Un ID indicado como `variable` (con `sensor` o sin él) da un error que dice que se indique como
`collection` o `image`, con su `band`: ninguna variable del catálogo tiene `/` en su nombre.

**Primero, qué es el ID.** `describe_asset` lee en Earth Engine qué es un ID, sin calcular nada: si es una imagen o una
colección, y por tanto si va en `collection` o en `image` (`use`; una colección sin fechas va en `image`), sus bandas
con su tamaño de píxel, sus fechas y, en los conjuntos de datos del catálogo de datos de Earth Engine, lo que dice su
ficha de cada banda (descripción, unidad, también en UDUNITS cuando se puede traducir, escala, desplazamiento y
clases), su licencia, su página y cómo citarlo. Sus `arguments` son los que calculan su primera banda. En cada
herramienta:

| Herramienta | Qué es el ID | Calcularlo |
|---|---|---|
| [Python](Python#13-otros-datos-de-earth-engine-por-su-id) | `describe_asset('IDAHO_EPSCOR/TERRACLIMATE')` | `collection=` o `image=`, con `band=`, `band_reducer=`, `band_scale=`, `band_offset=`, `unit=` y `terrain=`, en todas las funciones que calculan |
| [Línea de comandos](Línea-de-comandos#otros-datos-de-earth-engine-por-su-id) | `monitoreo asset IDAHO_EPSCOR/TERRACLIMATE` | `--collection` (en `series`, `image`, `trend` y `compare`) o `--image` (en `image`), con `--band` (varias, separadas por comas), `--band-reducer`, `--band-scale`, `--band-offset`, `--unit` y `--terrain` |
| [R](R#9-otros-datos-de-earth-engine-por-su-id) | `mo_asset("IDAHO_EPSCOR/TERRACLIMATE")` | `collection =` o `image =`, con `band =`, `band_reducer =`, `band_scale =`, `band_offset =`, `unit =` y `terrain =`, en todas las funciones `mo_*` que calculan |
| [Servidor MCP](MCP#otros-datos-de-earth-engine) y [asistente](Asistente#otros-datos-de-earth-engine) | herramienta `describe_asset` | los mismos argumentos en todas las herramientas que calculan: pídelo con el ID |
| [QGIS](QGIS#datos-de-earth-engine-por-su-id) y [app de Earth Engine](App-de-Earth-Engine#datos-de-earth-engine-por-su-id) | tema **Earth Engine data (by its ID)**: **Earth Engine ID** y **Read** | **Band** (o **Combine bands** y **Bands**), **Use as**, **Band scale**, **Band offset** y **Unit (UDUNITS)** |

El manual de cada herramienta usa los mismos tres ejemplos (y, para varias bandas, los dos de
[Varias bandas: su suma o su media](#varias-bandas-su-suma-o-su-media)):

- **`IDAHO_EPSCOR/TERRACLIMATE`, banda `pr`**: la precipitación de cada mes de TerraClimate (unos 4,6 km, desde 1958),
  una colección con fechas. Su ficha dice `mm`, los de cada mes, así que `unit='mm month-1'`. La precipitación anual es
  la métrica `sum` de las imágenes de cada año (`step='annual'`), y la suma de una tasa por mes es un total, en `mm`,
  como en el [clima](#clima-precipitación-temperatura-y-balance-de-agua) del catálogo. Es `PRECIP` de `TerraClimate`,
  lo que sirve para comprobarlo.
- **`WORLDCLIM/V1/BIO`, banda `bio01`**: la temperatura media anual de WorldClim 1.4 (el clima de 1960-1990), una imagen
  guardada en décimas de grado: `image`, `band_scale=0.1` y `unit='degC'`. Es `BIO01` de `WorldClim`.
- **`projects/sat-io/open-datasets/FABDEM`, banda `b1`**: FABDEM, el MDE Copernicus de 30 m sin bosques ni edificios
  (la altura del suelo, no la de las copas: ver la [elevación](#elevation-y-slope-elevación-y-pendiente)), del tema
  *Elevation and Bathymetry* (Elevación y batimetría) del
  [catálogo de la comunidad de GEE](#catálogo-de-la-comunidad-de-gee). Es una colección de teselas sin fechas: `image`,
  `unit='m'` y, para su pendiente, `terrain='slope'` sin `unit` (la pendiente está en grados: su unidad es `degree`, no
  `m`).

Qué cambia respecto a las variables del catálogo:

- **Sin filtros por píxel.** Los de MonitorEO (nubes, agua, nieve, aerosoles) están hechos para las variables de su
  catálogo, con sus bandas de calidad: estos datos conservan solo su propia máscara, los píxeles sin datos en Earth
  Engine. `quality` no se aplica (en QGIS y en la app sus casillas salen en gris) y, si el conjunto de datos tiene una
  banda de calidad, MonitorEO no la usa.
- **`where` funciona**: sus condiciones son variables del catálogo, p. ej. la precipitación de TerraClimate solo por
  encima de 1.500 m de `ELEVATION` ([Filtrar el área de estudio](#filtrar-el-área-de-estudio)).
- **Qué análisis.** Con `collection`: series temporales, mapas, estadísticas por polígono, GeoTIFF, tendencias,
  comparaciones de periodos, exportaciones a Google Drive y recetas. Con `image`: mapas, estadísticas por polígono,
  GeoTIFF y exportaciones de mapas; una serie temporal, una tendencia o una comparación dan un error antes de calcular.
  El [color verdadero](#color-verdadero-rgb-de-las-imágenes) y la [severidad de incendios](#severidad-de-incendios-dnbr)
  son solo para las variables del catálogo.
- **Las bandas con clases o con bits** (cubiertas del suelo, bandas de calidad) son códigos, no cantidades: la media o
  la mediana de dos clases no es una clase. Usa la métrica `mode` (el valor más frecuente), `min` o `max` en Python, la
  línea de comandos, R, el servidor MCP y el asistente; QGIS y la app de Earth Engine no tienen la moda: **Minimum** o
  **Maximum**. `describe_asset` avisa de ellas (en QGIS, la ayuda ⓘ de **Earth Engine ID** dice que se use el mínimo o
  el máximo).
- **El píxel** es el de la banda (`resolution_m` en `describe_asset`; con varias bandas, el de la primera) y, en
  regiones grandes, uno mayor, como con las variables.
- **Los resultados** nombran el ID, la banda (o cómo se combinan sus bandas) y, con `terrain`, `slope` o `aspect`
  (*IDAHO_EPSCOR/TERRACLIMATE pr*, *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*, *COPERNICUS/DEM/GLO30 DEM slope*),
  también cuando el ID se indica como la llamada entera (`ee.ImageCollection("...")`), y sus ficheros, el final del ID,
  la banda (o la combinación y las bandas) y `slope` o `aspect` (`TERRACLIMATE_pr_...`, `TERRACLIMATE_sum_aet_def_...`,
  `GLO30_DEM_slope`). Su unidad es la indicada (con `terrain`, `degree`): en las gráficas como `[mm]`, y en UDUNITS en
  el CSV, el README y el GeoTIFF. El README y los informes dicen qué datos, banda, escala, desplazamiento y unidad se
  calcularon y, en una colección, que no se descartó ningún píxel.
- **La unidad de una suma.** Con la métrica `sum`, una tasa por mes o por día (`mm month-1`, `mm day-1`, `mm d-1`,
  `mm/d`) o por los días de cada imagen (`mm (5 day)-1` de las péntadas de CHIRPS, `kg m-2 (8 day)-1`) da un total
  (`mm`, `kg m-2`), como la precipitación anual de TerraClimate; una tasa por hora o por segundo se queda como está.
- **Cómo se citan.** Cada resultado da sus referencias y créditos (ver
  [Referencias de los resultados](#referencias-de-los-resultados)):
  - los conjuntos de datos que ya usa el catálogo de MonitorEO (TerraClimate, WorldClim...), como dice este
    (Abatzoglou et al., 2018; Hijmans et al., 2005);
  - los demás conjuntos de datos del catálogo de datos de Earth Engine, como dice su ficha (STAC): los artículos de su
    cita, con su DOI (una referencia por cada DOI), y el conjunto de datos con su DOI o su página; como crédito, su
    licencia o sus condiciones de uso. Si no se puede leer su ficha (sin internet), el conjunto de datos con su página
    en ese catálogo y sus condiciones de uso, y `describe_asset` lo dice; la ficha se vuelve a leer un minuto después;
  - los datos cuyas condiciones de uso piden una línea de crédito sea cual sea el conjunto de datos, también fuera del
    catálogo de MonitorEO, con las mismas palabras que sus variables: los datos Copernicus Sentinel
    (`COPERNICUS/S1...`, `COPERNICUS/S2...`, `COPERNICUS/S3/...`, `COPERNICUS/S5P/...`: *Contains modified Copernicus
    Sentinel data* y los años), el Copernicus DEM (`COPERNICUS/DEM/...`, con sus referencias) y Landsat (`LANDSAT/...`:
    *Landsat Collection 2 Level-1 data courtesy of the U.S. Geological Survey*, o Level-2 en los ID con `_L2`);
  - los del [catálogo de la comunidad de GEE](#catálogo-de-la-comunidad-de-gee): el conjunto de datos con su página, que
    dice cómo citarlo, su licencia, y el propio catálogo (Roy et al., 2026);
  - cualquier otro *asset* (de `users/` o `projects/`): su ID, con su enlace al Code Editor. Añade la cita que pida su
    autor.
- **Los *assets* privados** (p. ej. `projects/mi-proyecto/assets/mi_mapa`) se leen con la cuenta que calcula. La cuenta
  compartida de MonitorEO y la app de Earth Engine leen **solo datos públicos**: el catálogo de datos de Earth Engine,
  el catálogo de la comunidad de GEE y los *assets* que su dueño comparte con cualquiera. Los tuyos, calcúlalos con tu
  cuenta de Earth Engine y tu proyecto ([Cuenta de Earth Engine](Cuenta-de-Earth-Engine)).

### Varias bandas: su suma o su media

Algunos datos guardan una magnitud en varias bandas: los 12 meses de un año en una imagen, las profundidades de una
propiedad del suelo, los términos de un balance. Con varias bandas en `band` y `band_reducer`, MonitorEO las combina en
**un valor en cada píxel**, su **suma** (`sum`) o su **media** (`mean`), que se calcula como una banda (mapas, series,
estadísticas, GeoTIFF, tendencias, comparaciones, recetas):

1. cada banda se multiplica por `band_scale` y se le suma `band_offset`, los mismos para todas;
2. en cada píxel **con datos en todas las bandas**, su suma o su media (un píxel al que le falta una banda queda sin
   datos: sin ella, una suma sería menor);
3. en los **píxeles de la primera banda**, que son los del resultado.

- **La unidad** es la de cada banda, y por tanto la de su suma o su media: indica la de las bandas. La suma de bandas
  **no convierte una tasa en un total**: 12 bandas mensuales en `mm` suman `mm`, así que su unidad es `mm`, no
  `mm month-1`. La métrica `sum` de las imágenes de una colección sí lo hace (la unidad de una suma, arriba).
- **Combina bandas de la misma magnitud**, con la misma escala y la misma unidad: `band_scale`, `band_offset` y `unit`
  valen para todas. En QGIS, una nota avisa cuando las bandas marcadas tienen píxeles de distinto tamaño o sus fichas dan
  otra unidad, otra escala u otro desplazamiento; en la app de Earth Engine, cuando sus píxeles son de distinto tamaño.
- En una colección, **solo se usan las imágenes que tienen todas las bandas**.
- `band_reducer` es **obligatorio** con dos bandas o más y un error con una, cada banda se da una vez, y `terrain` es
  solo para una banda: la pendiente de una suma de bandas no es la de una elevación. Todos esos errores salen antes de
  calcular ([Problemas frecuentes](Problemas-frecuentes#datos-de-earth-engine-por-su-id)).
- **Los resultados** dicen cómo se combinaron: el título, *IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*; los ficheros,
  `TERRACLIMATE_sum_aet_def` (con más de tres bandas, la combinación, cuántas son y la primera y la última, como
  `sum12_jan-dec`); y el README y los informes, *Earth Engine image collection IDAHO_EPSCOR/TERRACLIMATE, the sum of
  the bands aet and def on each pixel; values × 0.1 + 0 (each band, before the sum)*.

Los dos ejemplos del manual de cada herramienta:

- **`IDAHO_EPSCOR/TERRACLIMATE`, bandas `aet` y `def`, `sum`**: la evapotranspiración real más el déficit hídrico
  climático de cada mes de TerraClimate, que es la evapotranspiración de referencia (potencial: el déficit es `pet` −
  `aet`). Las dos están guardadas en décimas de mm (`band_scale=0.1`), los de cada mes: `unit='mm month-1'`. El total
  de cada año es la métrica `sum` de sus imágenes (`step='annual'`), en `mm`.
- **`WORLDCLIM/V1/BIO`, bandas `bio05` y `bio06`, `mean`**: la media de la temperatura máxima del mes más cálido y la
  mínima del mes más frío de WorldClim 1.4, una imagen guardada en décimas de grado: `image`, `band_scale=0.1` y
  `unit='degC'`.

```python
pet = dict(collection='IDAHO_EPSCOR/TERRACLIMATE', band=['aet', 'def'], band_reducer='sum', band_scale=0.1,
           unit='mm month-1')
mo.time_series({'wdpa_id': 389011}, **pet, start='1991-01-01', end='2020-12-31', step='annual', metric='sum')
mo.region_stats({'wdpa_id': 389011}, image='WORLDCLIM/V1/BIO', band=['bio05', 'bio06'], band_reducer='mean',
                band_scale=0.1, unit='degC')
```

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP | `band=['aet', 'def'], band_reducer='sum'` (o `band='aet, def'`) |
| Línea de órdenes | `--band aet,def --band-reducer sum` |
| R | `band = c("aet", "def"), band_reducer = "sum"` |
| Asistente | pídelo: *"la suma de las bandas aet y def de IDAHO_EPSCOR/TERRACLIMATE"* |
| QGIS | **Combine bands**: **Sum of the bands** o **Mean of the bands**, y las bandas marcadas en **Bands** |
| App de Earth Engine | **Combinar bandas**: **Suma de las bandas** o **Media de las bandas**, y las bandas marcadas |

### Buscar en el catálogo de datos de Earth Engine

Para encontrar datos que no tiene el catálogo de MonitorEO, MonitorEO busca en el **catálogo de datos de Earth Engine**
(sus 794 imágenes y colecciones de imágenes, sin sus tablas ni los conjuntos obsoletos) por **palabras en inglés**,
**fechas** y **zona**, como la búsqueda de conjuntos de datos de geemap (Wu, 2020): primero los que tienen más palabras
en su título, ID, palabras clave, proveedor o descripción (al menos la mitad de las palabras), sobre la zona; de las
colecciones de imágenes, las que tienen datos en el periodo, y las **imágenes**, capas fijas sin fechas (un MDE, el clima
de WorldClim), sean cuales sean sus fechas. Busca en una **copia de su índice** en MonitorEO, así que no necesita Earth
Engine ni internet (la app de Earth Engine busca en el título, el ID y las palabras clave). Cada resultado tiene su ID,
título, tipo (imagen o colección de imágenes), fechas, píxel y página en el catálogo; una colección **sin fecha final**
sigue (su última imagen es como mucho 120 días anterior a la copia del índice, o como mucho 30 días posterior, la de una
predicción: hay datos hasta hoy, con el retraso de cada conjunto). Después descríbelo por su ID (sus bandas, unidades y
cómo citarlo) y calcúlalo como arriba.

### Imágenes de MonitorEO: profundidad hasta la roca

Ningún catálogo de Earth Engine tiene una profundidad hasta la roca global (solo iSDAsoil, de África), así que
MonitorEO guarda la de España en una imagen pública que cualquier cuenta puede leer: la profundidad absoluta hasta la roca de
SoilGrids250m 2017 (BDTICM, en cm, píxel de 1/480 de grado, unos 250 m) de Shangguan et al. (2017,
[10.1002/2016MS000686](https://doi.org/10.1002/2016MS000686)), ISRIC - World Soil Information. Es el GeoTIFF de ISRIC
recortado a tres rectángulos (oeste, sur, este, norte, en grados): la península ibérica (-9,6, 35,9, 3,4, 43,9, que
incluye Portugal, Andorra y una franja del sur de Francia), Baleares (1,1, 38,6, 4,4, 40,1) y Canarias (-18,2, 27,6,
-13,3, 29,5); no Ceuta ni Melilla. Tiene los mismos valores y la misma rejilla, y no tiene datos entre los
rectángulos. Se usa como cualquier imagen por su ID:

| Argumento | Valor |
|---|---|
| `image` | `projects/ee-ugr-default-project/assets/monitoreo/depth_to_bedrock_soilgrids2017_es` |
| `band` | `BDTICM` |
| `unit` | `cm` (o `band_scale` 10 y `unit` `mm`) |

por ejemplo, la profundidad de la capa que limita las raíces del modelo Annual Water Yield de InVEST. Su **licencia es
la [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)**: hay que reconocer su autoría en todo uso público de
ella o de una obra hecha con ella, dejar clara su licencia, ofrecer con la ODbL toda versión adaptada que se use en
público y, si se redistribuye tras restricciones (como una cuenta), también una versión sin ellas. Los resultados del
paquete de Python, la línea de comandos, el servidor MCP, el asistente, el paquete de R y el complemento de QGIS la
citan (con SoilGrids250m, Hengl et al. 2017, [10.1371/journal.pone.0169748](https://doi.org/10.1371/journal.pone.0169748))
y dan ese crédito; en la app de Earth Engine, el asset (su enlace) los tiene en su descripción. El fichero original,
sin cuenta de Earth Engine:
[BDTICM_M_250m_ll.tif](https://files.isric.org/soilgrids/former/2017-03-10/data/BDTICM_M_250m_ll.tif) (8,5 GB, el
mundo). **En otras zonas**, recórtelo a su zona con `python -m monitoreo.bedrock clip DIR --bbox O S E N` (GDAL lee
solo las filas del rectángulo, sin descargar el fichero entero) y, con un proyecto de Earth Engine propio, súbalo como
imagen de su proyecto con `python -m monitoreo.bedrock upload DIR/BDTICM_M_250m_ll_clip.tif --bbox O S E N --project
SU_PROYECTO --bucket SU_BUCKET --asset projects/SU_PROYECTO/assets/...` (queda privada y sin propiedades: póngale la
cita y la licencia de ISRIC, ODbL 1.0, antes de compartirla); o use el GeoTIFF recortado como fichero local. Sus mantenedores hacen la imagen de España con `clip DIR` y `upload` (ver el módulo).

## Catálogo de la comunidad de GEE

El [catálogo de la comunidad de GEE](https://gee-community-catalog.org) (*GEE Community Catalog*) reúne conjuntos de
datos que los usuarios de Earth Engine comparten como *assets* públicos, la mayoría en
`projects/sat-io/open-datasets/...`: modelos de elevación, suelos, cubiertas del suelo, hidrología, clima, población,
incendios... No están en el catálogo de datos de Earth Engine ni en el de MonitorEO, pero se calculan como cualquier
[dato de Earth Engine por su ID](#datos-de-earth-engine-por-su-id). MonitorEO guarda una copia de su índice (licencia
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), con más de mil imágenes y colecciones de imágenes por sus
temas, para que todas las herramientas las listen sin Earth Engine y sin internet. Deja fuera sus tablas, que no son
ráster, y los conjuntos de datos de su tema *Insiders only*, que no son públicos.

Los temas del catálogo, cuyo nombre en inglés o en español vale en `theme`:

| Tema del catálogo | En español |
|---|---|
| Population & Socioeconomic | Población y socioeconomía |
| Geophysical, Biological & Biogeochemical | Geofísica, biología y biogeoquímica |
| Elevation and Bathymetry | Elevación y batimetría |
| Terrain and Topography | Relieve y topografía |
| Soil Properties | Propiedades del suelo |
| Global Land Use and Land Cover | Usos y cubiertas del suelo globales |
| Regional Land Use and Land Cover | Usos y cubiertas del suelo regionales |
| Hydrology | Hidrología |
| Oceans and Shorelines | Océanos y costas |
| Agriculture, Vegetation and Forestry | Agricultura, vegetación y bosques |
| Analysis Ready Data | Datos listos para el análisis |
| Global Utilities, Assets and Amenities Layers | Infraestructuras y servicios globales |
| Biodiversity, Ecosystems & Habitat Layers | Biodiversidad, ecosistemas y hábitats |
| Weather and Climate Layers | Tiempo y clima |
| Global Events Layers | Eventos globales |
| Disaster Response | Respuesta a desastres |
| Fire Monitoring and Analysis | Seguimiento y análisis de incendios |

Para usar uno de sus conjuntos de datos:

1. **Búscalo**: los temas, con cuántos conjuntos de datos tiene cada uno (`community_themes`), y los conjuntos de datos
   de un tema (`community_datasets(theme='Elevación y batimetría')`), o los que tienen unas palabras en su título, ID,
   proveedor o etiquetas (`text='fabdem'`), o de un tipo (`kind='image'` o `'image_collection'`). Cada uno tiene su
   `id`, `title`, `type`, `theme`, `provider`, `license`, `tags` y `docs`, su página en el catálogo.
2. **Lee qué es** con `describe_asset`: muchos son colecciones de teselas sin fechas, que van en `image`. El índice del
   catálogo no tiene las unidades, la escala ni el desplazamiento de las bandas: léelos en su página e indícalos con
   `unit`, `band_scale` y `band_offset`.
3. **Calcúlalo** con `collection` o `image` y `band`, como cualquier
   [dato por su ID](#datos-de-earth-engine-por-su-id).

| Herramienta | Temas | Conjuntos de datos |
|---|---|---|
| Python | `community_themes(lang='es')` | `community_datasets(theme, text, kind, limit)` |
| Línea de comandos | `monitoreo community` (`--lang es`: sus nombres en español) | `monitoreo community --theme "Elevation and Bathymetry"` (o `--text`, `--kind`, `--limit`) |
| R | `mo_community_themes("es")` | `mo_community(theme = "Elevation and Bathymetry")` |
| Servidor MCP y asistente | `community_themes` | `community_datasets`: *"¿Qué modelos de elevación tiene el catálogo de la comunidad de GEE?"* |
| QGIS y app de Earth Engine | tema **GEE Community Catalog**: **Theme of the catalog** | **Dataset**, que rellena el **Earth Engine ID** y lo lee |

- **Son públicos**: la cuenta compartida de MonitorEO y la app de Earth Engine los leen.
- **Cada uno tiene su licencia** (`license` y su página): muchos son CC BY 4.0, y algunos solo para uso no comercial,
  como FABDEM (CC BY-NC-SA 4.0). Los créditos de los resultados la dan.
- **Los mantienen sus autores**, ni Google ni MonitorEO: sus fechas, unidades y calidad son las que dice su página.
- **Cómo citarlos**: el conjunto de datos como pide su página (los resultados lo citan con su página y su proveedor) y
  el catálogo, que los resultados también incluyen:

  > Roy, S., Majumdar, S., & Swetnam, T. (2026). A community data commons for equitable Earth Science. EarthArXiv
  > (preprint, accepted in Earth's Future). https://doi.org/10.31223/X5WN4J
  >
  > Roy, S., Majumdar, S., & Swetnam, T. (2026). samapriya/awesome-gee-community-datasets: Community Catalog [Computer
  > software]. Zenodo. https://doi.org/10.5281/zenodo.7144933

Los mantenedores de MonitorEO actualizan la copia del índice ([Desarrollo](Desarrollo#catálogo)).

## Regiones

Una región es un diccionario (en Python), una lista (en R) o un objeto JSON (en el MCP y la línea de comandos) con
**una** de estas claves:

| Región | Python / JSON | R | QGIS |
|---|---|---|---|
| Área protegida de [WDPA](https://www.protectedplanet.net) por su ID | `{'wdpa_id': 389011}` o una lista de ID | `mo_wdpa(389011)` | Protected area (WDPA) |
| Área protegida por su nombre exacto | `{'wdpa_name': 'Sierra Nevada'}` | – | – |
| Ecorregión de [RESOLVE 2017](https://ecoregions.appspot.com) por su ID | `{'ecoregion_id': 793}` | `mo_ecoregion(793)` | – |
| La ecorregión de un punto | `{'ecoregion_at': [-3.3, 37.1]}` | `mo_ecoregion(lon = -3.3, lat = 37.1)` | Ecoregion at the center of the map |
| [Bioma](#biomas) de RESOLVE 2017 por su código (1 a 14, o 99 Roca y hielo) | `{'biome_id': 12}` o una lista | `mo_biome(12)` | – |
| El bioma de un punto | `{'biome_at': [-3.3, 37.1]}` | `mo_biome(lon = -3.3, lat = 37.1)` | Biome at the center of the map (su parte en el lienzo) |
| País entero (código ISO3), de [FAO GAUL 2025](https://data.apps.fao.org) | `{'country': 'ESP'}` | `mo_country("ESP")` | Country |
| Unidad administrativa de nivel 1 (región, comunidad, estado...) por su código GAUL | `{'admin1': 3880}` (Andalucía) | `mo_admin(3880, level = 1)` | Administrative unit (FAO GAUL) |
| Unidad administrativa de nivel 2 (provincia, distrito, municipio...) por su código GAUL | `{'admin2': 141938}` (provincia de Granada) | `mo_admin(141938, level = 2)` | Administrative unit (FAO GAUL) |
| Un [municipio de España](#municipios-de-españa) (nivel 3) por su código del INE | `{'admin3': '18134'}` (Monachil) o una lista | `mo_admin("18134", level = 3)` | Administrative unit, nivel 3 |
| La isla de un punto (de más de 1 km², [Global Islands](https://doi.org/10.1080/1755876X.2018.1529714)) | `{'island_at': [2.9, 39.6]}` | `mo_island(2.9, 39.6)` | Island at the center of the map |
| Un [océano o mar](#océanos-y-mares) de la OHI por su MRGID o su nombre en inglés | `{'sea': 3324}` o `{'sea': 'Alboran Sea'}` (mar de Alborán), o una lista | `mo_sea(3324)`, `mo_sea("Alboran Sea")` | Sea or ocean (IHO) |
| El mar de un punto | `{'sea_at': [-2.5, 36.0]}` | `mo_sea(lon = -2.5, lat = 36)` | Sea at the center of the map |
| Una cuenca de [HydroBASINS](https://doi.org/10.1002/hyp.9740) (HydroSHEDS) por su HYBAS_ID; con `upstream`, la cuenca entera aguas arriba de ella | `{'basin_id': 2080703400}` o una lista (de un nivel), y `'upstream': True` | `mo_basin(2080703400, upstream = TRUE)` | – |
| La cuenca de HydroBASINS de un nivel (1, gruesa, a 12, detallada) en un punto | `{'basin_at': [-3.6, 37.1], 'level': 8}` (y `'upstream': True`) | `mo_basin(lon = -3.6, lat = 37.1, level = 8)` | – |
| Rectángulo (grados) | `{'bbox': [-3.6, 36.9, -2.6, 37.3]}` (oeste, sur, este, norte; y `name`) | `mo_bbox(-3.6, 36.9, -2.6, 37.3)` | Map extent |
| Varios rectángulos, cada uno con su nombre | `{'boxes': {'Casa de Campo': [-3.77, 40.405, -3.72, 40.435], 'Coca': [-4.55, 41.2, -4.5, 41.24]}}` | `mo_boxes("Casa de Campo" = c(-3.77, 40.405, -3.72, 40.435), Coca = c(-4.55, 41.2, -4.5, 41.24))` | Una capa con los rectángulos |
| Punto, con un radio en metros | `{'point': [-3.31, 37.05], 'buffer': 500}` | `mo_point(-3.31, 37.05, 500)` | – |
| GeoJSON (geometría, Feature o FeatureCollection) | `{'geojson': ..., 'name_field': 'nombre'}` | `mo_geojson(...)` | – |
| Fichero vectorial (GeoPackage, shapefile...) | `{'file': 'zonas.gpkg', 'name_field': 'nombre'}` (y `layer`) | `mo_sf(sf::st_read("zonas.gpkg"), "nombre")` | Layer (selected features or all) |
| Un [perímetro oficial](#perímetros-oficiales) de [Copernicus EMS](https://mapping.emergency.copernicus.eu): la superficie quemada o inundada de una activación | `{'ems': 'EMSR375'}` (y `aoi`, `product`, `monitoring`) | `mo_ems("EMSR375")` | – |
| Un área quemada de [EFFIS](https://forest-fire.emergency.copernicus.eu) por su id | `{'effis_id': 17545}` o una lista | `mo_effis(17545)` | – |
| Una capa de un WFS (p. ej. las áreas quemadas del ICNF) | `{'wfs': URL, 'layer': 'BDG:ardida_2022'}` (y `cql_filter`, `filter`, `name_field`, `dissolve`) | `mo_wfs(URL, "BDG:ardida_2022")` | Añádela como capa |
| Un fichero vectorial de la web (p. ej. los perímetros de incendios de la REDIAM) | `{'url': URL}` (y `layer`, `filter`, `name_field`, `dissolve`) | `mo_url(URL)` | Añádelo como capa |

Con cualquiera de ellas, `within` deja solo su parte dentro de otra región
([Una región dentro de otra](#una-región-dentro-de-otra-within)).

- **Varios polígonos dan varias series**: una por área protegida, ecorregión, bioma o entidad, con su nombre (de
  `name_field`, o del campo `name` o `NAME`, igual en un GeoJSON, un fichero vectorial, un WFS, un fichero de la web y
  una capa de QGIS o de R). Sin ese campo, o sin valor en él, su número.
- **El nombre de un rectángulo o de un punto** es `bbox` o `point` en las tablas, las gráficas y los ficheros. Dale el
  suyo con `name`: `{'bbox': [-3.77, 40.405, -3.72, 40.435], 'name': 'Casa de Campo'}` (en R, `mo_bbox(..., name =
  "Casa de Campo")`).
- **Para comparar zonas, pídelas en una sola región** (`boxes`, una lista de ID o una capa): así todas se calculan con
  el mismo tamaño de píxel. Calculadas una a una sin `scale`, cada zona tiene el píxel que conviene a su tamaño (p. ej.
  10 m y 20 m), y parte de su diferencia puede venir del píxel. En `recovery_metrics`, una zona afectada y su control
  pueden ser dos rectángulos: `affected='Casa de Campo', control='Coca'`.
- **El ID de WDPA** (`SITE_ID`) se busca por nombre: `find_protected_areas('Doñana')` en Python y MCP,
  `mo_protected_areas("Doñana")` en R, `monitoreo parks Doñana` o el botón **Search** de QGIS. Un mismo nombre suele
  tener varias figuras (parque nacional, parque natural, ZEC, ZEPA...) con límites distintos. No importan las
  mayúsculas ni las tildes (`monfrague` encuentra *Monfragüe*; `donana`, *Doñana*): la palabra más larga del texto puede
  tener en el nombre como mucho una tilde (de las vocales, la ñ o la ç) que no se haya escrito, o las dos de «-ção». Si ningún nombre tiene
  el texto, salen los más parecidos (`monfrage` da *Monfragüe*), marcados como sugerencias (`closest`): comprueba cuál es
  antes de usarlo. La app de Earth Engine no da los parecidos.
- **Comprueba el contorno antes de calcular, sobre todo en lagunas, lagos y costas.** Algunas áreas de WDPA están dibujadas
  con muy pocos vértices. El sitio Ramsar del Mar Menor (102876) tiene 13 para 154 km²: toma tierra, salinas y mar abierto, y
  deja fuera parte de la laguna. Su Zona Especial de Conservación (555524031) tiene 4650 y sigue la orilla. La búsqueda da el
  número de vértices (`VERTICES`, en Python, R, MCP y la línea de comandos) y marca en todas las herramientas los contornos con
  muy pocos para su tamaño (`COARSE_OUTLINE`; «quizá un contorno aproximado»). La regla: la distancia media entre vértices (el
  perímetro dividido por su número) pasa del 15 % del lado de un cuadrado de la misma superficie. Al simplificar los contornos
  detallados de 20 humedales de España, Francia, Italia y Portugal hasta ese punto, en torno al 10 % de su superficie quedaba mal
  situada, y más por encima de él. Es un aviso, no una medida del error: un área cuyos límites son de verdad líneas rectas también sale
  marcada, y una laguna pequeña y redonda puede salir con un contorno correcto; un contorno con muchos vértices puede
  estar mal situado o incluir tierra. Míralo en el mapa.
- **Algunos ID de WDPA:**

  | Área protegida | ID de WDPA |
  |---|---|
  | Parque Nacional de Sierra Nevada | 389011 |
  | Parque Natural de Sierra Nevada | 349467 |
  | Parque Nacional de Doñana | 389012 |
  | Parque Natural de Doñana | 349268 |

- **Los sitios Ramsar** (humedales de importancia internacional) son áreas protegidas de WDPA: búscalos con
  `find_protected_areas('Doñana', designation='ramsar')`, `mo_protected_areas("Doñana", designation = "ramsar")`,
  `monitoreo parks Doñana --ramsar`, la casilla **Ramsar only** de QGIS o la de la app, o pidiéndoselo al asistente.
  Los que WDPA solo tiene como puntos (unos 300 de los ~2400) no sirven como región.
- **El código de una unidad administrativa** se busca por nombre: `find_admin_units('Granada', level=2,
  country='ESP')` en Python y MCP, `mo_admin_units("Granada", level = 2, country = "ESP")` en R, `monitoreo units
  Granada --level 2 --country ESP`, el botón **Search** de QGIS o la app, o pidiéndoselo al asistente, con o sin
  tildes y con los nombres más parecidos si ninguno tiene el texto, como las áreas protegidas. Las unidades
  son las de [FAO GAUL 2025](https://data.apps.fao.org) (licencia CC BY 4.0): nivel 1 (comunidades autónomas,
  regiones, estados...) y nivel 2 (provincias, distritos, municipios..., según el país). Cada una se llama por su
  nombre completo (*Granada, Andalucía, Spain*), porque los nombres se repiten de un país a otro. Un país es la unión
  de sus unidades de nivel 1, simplificada a 500 m. Un país o una región grande es un [área grande](#áreas-grandes),
  que se calcula por defecto en píxeles de 1 a 10 km: calcula con MODIS o el clima.
- <a id="municipios-de-españa"></a>**Los municipios de España** son las unidades administrativas de **nivel 3**: los
  8.132 municipios del [servicio INSPIRE de unidades administrativas](https://www.ign.es/wfs-inspire/unidades-administrativas)
  del Instituto Geográfico Nacional (IGN, licencia CC BY 4.0 ign.es; los límites tienen una incertidumbre de unos 40
  m), simplificados a unos 10 m (su superficie cambia un 0,01 % en la mediana), en una tabla pública de Earth Engine, la misma para todas las herramientas, también la app de Earth Engine. Cada
  uno se indica por su código del INE, 5 cifras (`'18134'`, Monachil), y se busca por nombre sin Earth Engine, en
  mayúsculas o minúsculas y con o sin tildes: `find_admin_units('monachil', level=3)`,
  `mo_admin_units("monachil", level = 3)`, `monitoreo units monachil --level 3`, el nivel 3 en QGIS y la app, o el
  asistente. Una búsqueda en el nivel 1 o 2 que no encuentra nada avisa si algún municipio de España tiene ese nombre
  (*use level 3 (Isla Mayor, 41902)*) y que una isla entera (La Gomera) es la región `island_at`. Los nombres se repiten (Castejón, Torrent...): cada uno va con su provincia. Las mancomunidades y
  facerías no son municipios, así que no están. Todo resultado de un municipio cita al IGN, y cada municipio de la
  tabla tiene las propiedades `source`, `citation`, `license`, `license_url` y `modifications`, que acompañan a las
  geometrías exportadas desde Earth Engine (el asset también las tiene, con una `description`).
- Las islas son las de más de 1 km² de Global Islands (Sayre et al. 2019, licencia CC BY-SA 4.0), con su nombre si lo
  tiene (en inglés: *Majorca*).
- Los ficheros vectoriales necesitan GDAL (lo trae el entorno de conda y QGIS).

### Perímetros oficiales

<a id="perímetros-oficiales"></a>Los perímetros que publican los servicios oficiales también son regiones. MonitorEO
los descarga una vez, en `~/MonitorEO/perimeters` (junto a cada fichero, una nota de dónde viene y cuándo), manda sus
polígonos a Earth Engine simplificados a 5 m y los cita con las líneas de créditos que piden sus fuentes:

- **Copernicus EMS** (cartografía rápida): `{'ems': 'EMSR375'}` es el evento observado (la superficie quemada de un
  incendio, la inundada de una inundación) de cada área de interés (AOI) de la activación, una entidad cada una, de su
  producto de *grading* o, si no tiene, de su última delineación (su último seguimiento). `aoi` (su número), `product`
  (`'delineation'` o `'grading'`) y `monitoring` (su número; 0 es el primer producto) eligen otros. Funciona con las
  activaciones del panel de EMS (desde 2023) y con las anteriores, cuyos paquetes vectoriales enlaza su página. La
  línea de créditos es la de las [pautas de cita de EMS](https://mapping.emergency.copernicus.eu/about/citation-guidelines/),
  p. ej. *Copernicus Emergency Management Service (© 2019 European Union), [EMSR375] La Granja de San Ildefonso
  (AOI01): Grading Map*.
- **EFFIS**: `{'effis_id': 17545}` es un área quemada del Sistema Europeo de Información sobre Incendios Forestales
  (de 2000 a hoy), con el nombre de su lugar, su fecha y sus hectáreas. `find_burnt_areas` las busca en una región
  (`find_burnt_areas({'wdpa_id': 555546231}, start='2016-01-01', min_area_ha=50)`) o en un país
  (`find_burnt_areas(country='PT', start='2022-01-01', end='2022-12-31')`), de mayor a menor: también
  `monitoreo burnt`, `mo_burnt_areas()`, el servidor MCP y el asistente. EFFIS solo sirve por lugar las áreas
  quemadas **desde 2016**: las de 2000 a 2015 de una región se piden por los países que toca y se dejan las que su perímetro
  toca la región, lo que tarda unos segundos más (el incendio de Garajonay de 2012, 8639, así). Si el periodo empieza antes de
  2000, o EFFIS no contesta para esos años, un aviso dice qué años no se han buscado: una lista vacía no prueba que no hubo
  incendios, y EFFIS no tiene todos los pequeños. Una región
  que es solo un país, `{'country': 'ESP'}`, se pide por su país: las áreas quemadas que EFFIS registra en él, en
  segundos y sin su contorno, así que no está entre ellas un incendio del país vecino que cruza la frontera, y la fecha
  final (`finaldate`) queda vacía. Se citan con San-Miguel-Ayanz et al. (2012),
  [doi:10.5772/28441](https://doi.org/10.5772/28441).
- **Un WFS**: `{'wfs': 'https://si.icnf.pt/wfs/areas_ardidas', 'layer': 'BDG:ardida_2022', 'cql_filter': 'AreaHaSIG >
  10000', 'name_field': 'Cod_SGIF'}` son las áreas quemadas del ICNF (Portugal) de 2022 de más de 10.000 ha.
  `cql_filter` va al servidor (lo entiende GeoServer), `filter` es una condición de OGR SQL que se aplica tras la
  descarga y `dissolve` une todas las entidades en una. Las capas de un WFS están en su GetCapabilities.
- **Un fichero de la web**: `{'url': ...}` (GeoJSON, GeoPackage, KML, un shapefile comprimido...), con `layer`,
  `filter`, `name_field` y `dissolve`, p. ej. los perímetros de incendios que la REDIAM (Andalucía) publica como
  ficheros. No se usa un servidor cuyo certificado no se puede verificar: descarga el fichero tú y dalo como
  `{'file': ...}`.
- Las respuestas de los servicios se guardan 7 días, y los productos de EMS para siempre (cada versión tiene su propio
  nombre). Las descargas de más de 500 MB se rechazan. La app de Earth Engine no puede descargar fuera de Earth Engine,
  así que no los tiene; en QGIS, añade el WFS o el fichero como capa, que es una región.

### Biomas

Un bioma de RESOLVE Ecoregions 2017 ([Dinerstein et al., 2017](https://doi.org/10.1093/biosci/bix014)) es una región
como las demás: `{'biome_id': 12}`, por su código (de 1 a 14, o 99, Roca y hielo: la tabla de
[ECOREGION y BIOME](#ecoregion-y-biome-ecorregiones-y-biomas), o `list_classes('BIOME')`), o una lista de ellos (un
polígono por bioma); o `{'biome_at': [lon, lat]}`, el bioma de la ecorregión de un punto (ninguno en el mar).

- Cada bioma es **la unión de sus ecorregiones**, las de la tabla de clases de MonitorEO (así Roca y hielo, el 99,
  también lo es), con una tolerancia de 100 m, y se llama por su nombre en inglés (*Mediterranean Forests, Woodlands &
  Scrub*).
- **Un bioma entero abarca continentes**: el mediterráneo está en cinco regiones del mundo, y la tundra y los bosques boreales dan la
  vuelta al mundo. Calcúlalo **dentro de otra región** (`within`, abajo), o con MODIS o el clima, píxeles gruesos y un
  paso anual o mensual. Sus estadísticas y sus mallas van en una proyección de áreas iguales
  ([Proyección de los cálculos](#proyección-de-los-cálculos)).
- **`within` recorta su contorno.** Para los píxeles de un bioma en un país, al píxel de la capa `BIOME`, usa mejor el
  país con una condición de `where` sobre las clases de `BIOME` (`{'variable': 'BIOME', 'sensor': 'RESOLVE',
  'classes': [12]}`), o las zonas de las clases de `BIOME` ([ECOREGION y BIOME](#ecoregion-y-biome-ecorregiones-y-biomas)).
- Los resultados citan las ecorregiones de RESOLVE (Dinerstein et al., 2017) como la región.

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP, línea de órdenes | `{'biome_id': 12}`, `{'biome_at': [-3.3, 37.1]}`, `{'biome_id': 12, 'within': {'country': 'ESP'}}` |
| R | `mo_biome(12)`, `mo_biome(lon = -3.3, lat = 37.1)`, `mo_biome(12, within = mo_country("ESP"))` |
| Asistente | pídelo: *"NDVI anual de MODIS del bioma mediterráneo en España"* |
| QGIS | **Region**: **Biome at the center of the map**, el bioma que contiene el centro del lienzo, solo su parte en la extensión del mapa |
| App de Earth Engine | **Región**: **Bioma**, pulsando en el mapa: su parte en la vista del mapa, con el límite de 100 000 km² de la app (más con MODIS o el clima: [áreas grandes](#áreas-grandes)) |

### Océanos y mares

Los océanos y mares son las 101 **áreas marinas de la Organización Hidrográfica Internacional** (OHI, sus *Limits of
Oceans and Seas*, con el océano Austral de Marine Regions), de la intersección de las zonas económicas exclusivas y las
áreas marinas de la OHI, versión 5, de [Marine Regions](https://www.marineregions.org) (Flanders Marine Institute,
2024, [doi:10.14284/699](https://doi.org/10.14284/699), licencia CC BY 4.0): sus 572 partes (un mar por cada zona
económica exclusiva y por la alta mar) unidas por mar, en una tabla pública de Earth Engine, la misma para todas las
herramientas, también la app de Earth Engine. (*IHO Sea Areas*, de 2018, tiene licencia CC BY-NC-SA 4.0: no comercial
y compartir igual.)

- Un mar se indica por su **MRGID** (el identificador de Marine Regions: 3324, el mar de Alborán) o por su **nombre en
  inglés**, en mayúsculas o minúsculas y con o sin tildes (`'Alboran Sea'`), o por una lista de ellos (un resultado por
  mar): `{'sea': 3324}`, `{'sea': 'Alboran Sea'}`; o como el mar de un punto, `{'sea_at': [-2.5, 36.0]}` (ninguno en
  tierra).
- Se buscan por nombre sin Earth Engine: `find_seas('alboran')` en Python y MCP, `mo_seas("alboran")` en R,
  `monitoreo seas alboran`, **Sea or ocean (IHO)** en QGIS y la app, o pidiéndoselo al asistente. Cada uno viene con su
  superficie (km², la de Marine Regions) y sus límites.
- **Los océanos son lo que queda de ellos fuera de sus mares**: el océano Atlántico Norte no tiene ni el mar del Norte
  ni el Mediterráneo. Y un mar puede ser varias áreas: el Mediterráneo son nueve (el mar de Alborán, el mar Balear
  (Ibérico), los mares de Liguria, Tirreno, Adriático, Jónico y Egeo, y sus cuencas occidental y oriental), que se dan
  como una lista; `find_seas('mediterranean')` da sus dos cuencas.
- Los polígonos se simplifican a unos 100 m (0,001°) y, los de más de 100.000 km², a 1 km (0,01°), porque esos se
  calculan en píxeles de 1 a 10 km: su superficie cambia un 0,07 % en la mediana, y hasta un 4 % en los mares de fiordos
  y deltas de latitudes altas (los mares de Noruega, Láptev y Beaufort).
- **Solo algunas variables tienen datos en mar abierto**: del catálogo, la clorofila a de MODIS (`Chl-a`, sensor
  `Modis`: el Ocean Color L3SMI de Aqua y Terra, 4,6 km; en la copia del catálogo de datos de Earth Engine de MonitorEO
  sus imágenes acaban el 30 de noviembre de 2025, y un periodo posterior lo avisa). El resto del catálogo es de tierra
  (los productos de tierra de MODIS, ERA5-Land, TerraClimate, CHIRPS, WorldClim...), y Sentinel-2 y Landsat solo ven
  las aguas costeras (Sentinel-2, [hasta 20 km de la costa](https://sentinel.esa.int/web/sentinel/user-guides/sentinel-2-msi/revisit-coverage),
  y el Mediterráneo y los mares cerrados): sus resultados sobre un mar lo dicen en un aviso. Otros datos del mar se calculan por su ID
  ([Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id)), p. ej. la temperatura de la superficie del mar
  de NOAA OISST, `NOAA/CDR/OISST/V2_1`.
- **El mar Mediterráneo entero** es una región más, `{'sea': 1905}` o `{'sea': 'Mediterranean Sea'}` (MRGID del
  [nomenclátor de Marine Regions](https://www.marineregions.org/gazetteer.php?p=details&id=1905)): sus 10 áreas marinas
  de la OHI (las cuencas occidental y oriental, los mares de Alborán, Baleares, Liguria, Tirreno, Adriático, Jónico y
  Egeo y el estrecho de Gibraltar; no el mar de Mármara) unidas, con un valor por paso y no uno por área. Las búsquedas
  de *Mediterranean* lo dan primero. Una lista de mares, en cambio, da un resultado por mar.
- La mayoría de los mares (75 de los 101) tienen más de 100.000 km²: son [áreas grandes](#áreas-grandes).
- Los resultados de un mar citan Marine Regions, con su línea de crédito.
- **La tabla lleva su atribución**: cada mar de la tabla pública de Earth Engine
  (`projects/ee-ugr-default-project/assets/monitoreo/seas_iho`) tiene las propiedades `source`, `citation`, `doi`,
  `license` (`CC-BY-4.0`), `license_url` y `modifications` (lo que MonitorEO cambió: la unión por mar, las
  reparaciones, la simplificación y el redondeo de las coordenadas), que acompañan a las geometrías exportadas desde
  Earth Engine; el asset también las tiene, con una `description` y el aviso legal de Marine Regions (los datos no tienen
  valor legal ni sirven para navegar). Los datos originales y sus versiones actuales están en
  [marineregions.org](https://www.marineregions.org).

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP, línea de comandos | `{'sea': 3324}`, `{'sea': ['Alboran Sea', 'Balearic (Iberian Sea)']}`, `{'sea_at': [-2.5, 36.0]}` |
| R | `mo_seas("alboran")`, `mo_sea(3324)`, `mo_sea(lon = -2.5, lat = 36)` |
| Asistente | pídelo: *"clorofila mensual de MODIS en el mar de Alborán en 2020"* |
| QGIS | **Region**: **Sea or ocean (IHO)** (búsqueda por nombre) o **Sea at the center of the map** |
| App de Earth Engine | **Región**: **Mar u océano (IHO)**, por nombre o pulsando en el mapa |

### Una región dentro de otra (within)

Cualquier región admite `within`, otra región con superficie: de cada polígono queda solo su parte dentro de ella, y los
que quedan fuera se dejan fuera. El bioma mediterráneo en España es `{'biome_id': 12, 'within': {'country': 'ESP'}}`, y
el Parque Nacional de Sierra Nevada en la provincia de Granada, `{'wdpa_id': 389011, 'within': {'admin2': 141938}}`.

- La región de `within` es cualquiera de las de arriba (también con su propio `within`); un punto necesita un radio
  (`buffer`).
- La intersección se calcula con una tolerancia de 100 m. Con un bioma, solo se unen sus ecorregiones que tocan la
  región de `within`, lo que lo abarata mucho.
- El título de los resultados añade *within* y la otra región, y sus referencias incluyen las de ella (p. ej. FAO GAUL
  para un país).
- En R, `mo_biome(12, within = mo_country("ESP"))` o, con cualquier región, `r <- mo_wdpa(389011); r$within <-
  mo_admin(141938, level = 2)`; en QGIS y la app de Earth Engine, el bioma se recorta así a la vista del mapa.

### Proyección de los cálculos

Las estadísticas de una región (series, estadísticas de un mapa, superficies por clase) se calculan en píxeles
cuadrados de una proyección en metros, y los GeoTIFF van en ella con `crs='auto'`, el valor por defecto:

- la **zona UTM** (WGS 84) del centro de la región;
- o **EPSG:6933** (WGS 84 / NSIDC EASE-Grid 2.0 Global, de áreas iguales), si la región abarca **más de 40° de
  longitud**, donde una zona UTM la deformaría: un bioma entero, Rusia, el mar Mediterráneo. España con las Canarias
  abarca unos 22°: UTM. Las herramientas se la dan a Earth Engine por su definición (su WKT), porque Earth Engine no
  reconoce el código EPSG:6933; las respuestas, los README y los GeoTIFF la llaman EPSG:6933. Antes de monitoreo
  0.3.65 (complemento de QGIS 0.3.55), los cálculos de estas regiones fallaban con *"Projection: The CRS of a map
  projection could not be parsed"*.

Una región que cruza el meridiano de 180° (una isla o una unidad de Fiyi) se mide por su anchura real, no por sus
límites en longitud y latitud (que entonces van de -180° a 180°): una pequeña conserva la zona UTM de su centro.

Con otro `crs` (p. ej. `crs='EPSG:25830'`), los GeoTIFF van en ese. La app de Earth Engine usa la misma regla.

### Áreas grandes

Una región de **más de 100.000 km²** (su polígono mayor: un país, un bioma, la mayoría de los mares) es un área grande:
sus series, tendencias, comparaciones, estadísticas, superficies por clase y los mapas para descargar se calculan por
defecto en píxeles de **1 a 10 km**, los que dan cerca de un millón de píxeles (diez millones para las superficies por
clase), redondeados a 1, 2, 5 o 10 km, y nunca más finos que los de los datos. Las regiones menores conservan el píxel de
los datos, o uno mayor para cerca de un millón de píxeles, como antes.

| Región | km² | NDVI de MODIS (250 m) | Chl-a de MODIS (4,6 km) |
|---|---|---|---|
| Mar de Alborán | 54.482 | 250 m (no es un área grande) | 4,6 km |
| España | unos 506.000 | 1 km | – |
| Mar Mediterráneo, cuenca occidental | 475.507 | 1 km | 4,6 km |
| Océano Atlántico Norte | 34.363.916 | 10 km | 10 km |

- Un `scale` (estadísticas) o `resolution` (mapas) dado se usa tal cual, p. ej. `scale=250` para el NDVI de MODIS en sus
  propios píxeles, que tarda más y gasta más EECU.
- Los mapas en pantalla (capas del mapa) los dibuja Earth Engine a la escala del zoom: la regla no es para ellos.
- En la app de Earth Engine, un área grande (hasta 100 millones de km², todos los océanos) solo se calcula con datos de
  píxeles de 250 m o más (MODIS, el clima); Sentinel-2 (hasta 5.000 km²) y Landsat (hasta 100.000 km²) mantienen sus
  límites.

## Periodo y temporada

- **Periodo**: primer y último día, ambos incluidos, como `AAAA-MM-DD` (`'2022-01-01'`, `'2023-12-31'`).
- **Temporada** (opcional, `season`): solo esos días de cada año, como `['MM-DD', 'MM-DD']`. `['06-01', '09-30']` es
  el verano de cada año; `['11-01', '02-28']` cruza el año y cuenta en el año en que empieza.

### Los nombres de las temporadas

Una temporada que cruza el año nuevo es de dos años, y su nombre dice los dos: con `['10-01', '06-30']` y el paso anual, el
valor de octubre de 2022 a junio de 2023 es **2022-23** en los gráficos, las tablas, los avisos, las líneas de cifras del
asistente y el visor de resultados. La nieve de 2022-23 es la del invierno de 2023, no la del de 2022, que es 2021-22; y una
tendencia de «2000-01 a 2024-25» tiene 25 temporadas. Si el periodo empieza o acaba dentro de una temporada, la parte que
queda lleva el nombre de la entera (desde el 1 de enero de 2000, la primera es 1999-00).

En las gráficas con paso anual, la etiqueta de cada año o temporada está debajo de su punto, que va en el primer día de su
temporada: con `['07-01', '10-31']`, el valor de 2020 está en el 1 de julio de 2020, y su etiqueta también. Si no caben todas,
se escribe una de cada varias.

Los archivos conservan números y fechas, para que cualquier programa los lea: en el CSV, `date` es el día en que empieza la
temporada (`2022-10-01`), y las columnas de años (`first_year`, `last_year`) tienen el año en que empieza (2022). Los demás
pasos (meses, 16 días) y las temporadas dentro de un año conservan sus fechas.

### Las fechas de los datos

Cada colección de imágenes tiene sus fechas. El Sentinel-2 de MonitorEO es su reflectancia de superficie
(`COPERNICUS/S2_SR_HARMONIZED`, nivel 2A, SR), que empieza el 28-3-2017, aunque la reflectancia en el techo de la
atmósfera de Sentinel-2 en Earth Engine (`COPERNICUS/S2_HARMONIZED`, nivel 1C, TOA, sin corrección atmosférica)
empieza en junio de 2015; y algunas colecciones terminaron (`MODIS/MOD09GA_006_NDWI`, el NDWI diario de MODIS, en
febrero de 2023: sin colección, el NDWI de MODIS es el de la reflectancia de 8 días de Terra, `MODIS/061/MOD09A1`, que
sigue; el diario, solo dando su colección). Todas las herramientas comprueban el periodo con ellas antes de calcular, con las fechas de la copia del índice
del [catálogo de datos de Earth Engine](https://developers.google.com/earth-engine/datasets) que guarda MonitorEO (se
actualiza en cada versión):

- un periodo que **termina antes de la primera imagen** de los datos, cae entre Landsat 5 y Landsat 8 (de mayo de 2012 a
  marzo de 2013) o **empieza después de hoy** (sean cuales sean los datos) es un error que dice las fechas de los datos;
- un periodo que **empieza antes de la primera imagen**, o termina (o incluso empieza) después de la última de datos que
  terminaron en esa copia, se calcula con un aviso de que esos días no tienen datos (Earth Engine puede haber añadido
  imágenes después de la copia, como hace cada año con TerraClimate); p. ej., para una serie del NDVI de Sentinel-2 de
  2016 a 2026 (los textos de las herramientas están en inglés): *The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized
  Sentinel-2 MSI, Level-2A (SR)) start on 2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months
  have no data.* Cada herramienta lo muestra: en la respuesta (`warnings`) y como aviso de Python, como aviso de R, en
  una línea `WARNING:` de la línea de comandos, en la barra de mensajes y la ventana del resultado en QGIS, en un aviso
  del asistente y encima del resultado de la app de Earth Engine. Los de una condición de `where` (**Only the pixels
  where**) empiezan por *where, the condition on NDVI (Sentinel-2): ...*: son de la variable de esa condición, no del
  resultado.

Los resultados dicen también de qué datos salen sus valores (`data_source`): las colecciones de Earth Engine y su
título, con su nivel de producto; sus gráficas lo dicen en una línea debajo, y **How it is computed** de los informes y
del asistente en **Data source**, p. ej. *Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*.
La de Landsat nombra las colecciones del periodo: *LANDSAT/LC08/C02/T1_L2 and LANDSAT/LC09/C02/T1_L2 (USGS Landsat 8 and
9 Level 2, Collection 2, Tier 1)* desde 2016. `describe_variable` (`mo_describe()` en R, `monitoreo info` en la línea de
comandos) da el primer y el último día de las imágenes de una variable, `data_dates` (`end` vacío: siguen), y su
`data_source`. Los datos de Earth Engine indicados por su ID se comprueban con las fechas de su ficha del catálogo de
datos de Earth Engine, si la tienen (no en la app de Earth Engine, cuya copia del índice solo tiene sus años); su última
imagen es la del día anterior al final de la extensión de la ficha, que en una colección anual es el final de su último
año (`ESA/WorldCover/v200`, de 2021, termina el 2022-01-01). Los mapas de cada paso de un resultado que ofrecen el
asistente (**Date**, **▶ Play**) y el complemento de QGIS (**Map of**) son solo los que tienen imágenes de los datos.

### El orden de los avisos

Un resultado puede tener varios avisos. Todas las herramientas los dan en este orden, sea cual sea el orden en que se
encuentran:

1. **Lo que puede cambiar la conclusión**: una tendencia que deja de ser significativa con MK-AR1 (la prueba de Mann-Kendall
   para años que dependen del anterior), una que depende de la métrica de cada año (media o mediana), una tendencia que cambia
   dentro del periodo, un control que también cambió, hectáreas contadas solo en una parte de la región, un salto del sensor o de la hora de sus imágenes, la marea...
2. **Cuánto de la región y del periodo tiene datos**: pasos que ven una parte de la región o pocos días, días sin imágenes,
   zonas pequeñas, y cualquier otro aviso.
3. **Notas sobre los sensores**: las imágenes tardías de Landsat 7, las de Landsat 5 que se dejan fuera por sus defectos.

El orden dice qué leer primero, no que los últimos no importen: un paso visto en parte también puede mover una tendencia.

En una [tabla de tendencias por zonas](#tendencias-por-zonas-depende-la-tendencia-de-la-altitud) hay **un solo aviso de cada tipo
para todas las zonas**: los años que comparten todas y, después, solo los de algunas (*Also in some zones: 1988, 1995 in
Trees*). Si no comparten ninguno, los de cada zona (*By zones: 1992 in Cropland; 2014 in Trees, Grassland*). El porcentaje y las
fechas de un año son los de la zona que menos ve de él, y cada lista nombra unos pocos y dice cuántos más hay. La lista
completa, con cada paso de cada zona, está en `partial_steps` de la respuesta del paquete y en el atributo `partial_steps` de
R; el servidor MCP da los 40 pasos con menos datos y cuántos hay (`partial_steps_total`).

En las respuestas del paquete y del servidor MCP, `main_warnings` es cuántos de los primeros `warnings` son del grupo 1. El
[asistente](Asistente) muestra esos y pliega los demás. La línea de comandos escribe los avisos al final del cálculo, no
mientras calcula.

### Los huecos dentro de una colección

Una colección puede tener huecos entre su primera y su última imagen. La clorofila de MODIS-Aqua en Earth Engine
(`NASA/OCEANDATA/MODIS-Aqua/L3SMI`), por ejemplo, no tiene imágenes del 1-7-2021 al 24-8-2021, del 1-11-2021 al 3-12-2021
ni del 1-4-2022 al 14-4-2022: la media anual de 2021 sale de 275 de sus 365 días, sin casi todo el mínimo del verano. MonitorEO
compara las imágenes de cada paso con las que debe tener según el **calendario de la colección** (una al día, al mes o cada
4, 8 o 16 días), no con las de los demás años, porque así no toma por un hueco un año bisiesto ni un satélite nuevo:

- **Cuándo es un hueco**: el paso tiene menos del **80 %** de sus imágenes (en una suma, menos del 95 %; de 3 o 4 imágenes,
  si le falta más de una). Los dos límites son convenciones de MonitorEO, no umbrales de la literatura.
- **Landsat, Sentinel-2, ECOSTRESS y MAIAC** no tienen un número fijo de imágenes: en ellos cuentan los días del paso dentro de las
  fechas de sus datos. Con Landsat se marcan 2012 y 2013 (entre Landsat 5 y Landsat 8: 2013 tiene 289 de sus 365 días, el
  79 %) y 1984; con Sentinel-2, 2017, que empieza el 28 de marzo. Los huecos de estas colecciones en un sitio (nubes,
  órbitas) se ven en `n_images` y con `image_count`.
- **En una serie temporal** el valor se queda, con un aviso (*275 of its 365 images*), un rombo hueco en las gráficas y
  `partial` 1 en el CSV. Un paso sin ninguna imagen no tiene valor, y el aviso también lo nombra.
- **Las tendencias, las anomalías estandarizadas, las comparaciones, la recuperación y las rupturas dejan fuera esos pasos**, en
  las tablas y en los mapas. Si así no quedan años suficientes, un error lo dice.
- **Solo un aviso**: los mapas de la media de varios años o meses (`temporal='annual'` o `'monthly'`), las animaciones (no en la
  app de Earth Engine) y las comparaciones de todas las imágenes de dos periodos (`temporal='period'`).
- **Sin comprobar**: el mapa de un solo periodo (`temporal='period'`) y los datos dados por un ID que no está en el catálogo
  de MonitorEO.

Dejarlos fuera no es siempre lo que menos error da. Con el hueco de 2021 simulado en cada año de una serie completa, el error medio de la
pendiente de Sen es menor sin ese año en las variables muy estacionales (temperatura del suelo: 0,08 frente a 0,11 °C por
década), y mayor en las que lo son menos (clorofila: 0,006 frente a 0,003 mg m⁻³ por década), porque también se pierde un
año. MonitorEO lo deja fuera porque el sesgo no se ve en el resultado y la falta de un año sí. Dos formas de
no perderlo: una `season` sin el hueco (de febrero a abril, 2021 está completo), o `deseasonalize`, que calcula el año
con sus otros meses.

## Del montón de imágenes a un número: métrica y estadístico

Una serie temporal resume los datos dos veces:

1. **En el tiempo, en cada píxel** (`metric`): las imágenes de cada paso (`step`) se reducen a una por píxel. Pasos:
   `'daily'` (cada día con imágenes), `'16-day'` (bloques de 16 días desde el 1 de enero), `'monthly'` y `'annual'`.
2. **En el espacio, sobre la región** (`stat`): los píxeles de esa imagen se reducen a un valor por polígono.

Métricas y estadísticos, para **cualquier variable continua** del catálogo (todas salvo las capas categóricas,
`ECOREGION` y `BIOME`): `mean` (media), `median`
(mediana), `min`, `max`, `std` (desviación típica), `cv` (coeficiente de variación, en %) y percentiles `pN` (`p5`,
`p25`, `p75`, `p95`, `p2.5`...); como métrica, también `sum`, `count` y `mode`. Cada fila de la serie lleva además
`n_images`, las imágenes de ese paso sobre su región (en la suma de la ET y el LE, las que tienen en él alguno de sus 8 días), y `n_pixels`, los píxeles válidos que entraron en el valor: un valor con pocos
píxeles (casi todo nublado) es poco fiable. Con varias regiones en la misma llamada, como un lugar y su control, `n_images` cuenta las de cada región por separado,
las mismas que si se calcula sola. Hasta la versión 0.3.176 del paquete, cada región tenía las imágenes de todas juntas: 73 en vez de 36 y 37 en las marismas de Santoña y de Urdaibai en
el verano de 2017 (WAVI de Sentinel-2). `n_images` cuenta escenas, no días: una región en dos teselas de Sentinel-2 tiene dos imágenes en cada pase. `n_pixels` [no es una superficie](#n_pixels-no-es-una-superficie). La frecuencia de nieve (SCF) y la de nubes (CF) solo tienen la media de sus
imágenes como métrica, los días de nieve (SCD) la métrica `days` y el día de deshielo (SMOD) la métrica `melt`, pero cualquier estadístico sobre la región y entre años; las capas fijas (elevación, pendiente,
TWI, WorldClim) no tienen imágenes ni métrica, solo los estadísticos de su mapa en la región (`region_stats`). Las capas
categóricas (`ECOREGION`, `BIOME`) tienen códigos de clases: su estadístico sobre la región es la clase mayoritaria
(`mode`) o el número de píxeles (`count`), y la superficie de cada clase la da `area_by_class`
([ECOREGION y BIOME](#ecoregion-y-biome-ecorregiones-y-biomas)).

### n_pixels no es una superficie

`n_pixels` dice cuántos datos tiene un valor. Cuenta como entero cada píxel válido que toca la región, también los de su borde,
de los que solo una parte está dentro. No lo multipliques por la superficie de un píxel: el resultado es mayor que la región,
tanto más cuanto más grueso es el píxel y más pequeña o irregular la región. En el Parque Nacional de Aigüestortes
(Pirineos), 756 píxeles de la nieve de MODIS serían 18.900 ha con sus 500 m nominales, o 16.200 ha con los 463 m que miden en realidad, y
el parque tiene 13.900 ha: las partes de esos píxeles que quedan dentro suman 646 enteros.

La media de la región no cambia por esto: en ella cada píxel pesa por la parte que está dentro. Para hectáreas, usa
[`area_by_class`](#superficie-por-clase), que suma solo la parte de cada píxel dentro de la región; para la parte de la
región con datos, la columna `coverage`.

### Desviación típica y coeficiente de variación

Miden cuánto varían los valores: los de las imágenes de cada píxel (como `metric`), los de los años (como
`interannual`, ver [Mapas](#mapas-agregación-en-el-tiempo)) o los de los píxeles de la región (como `stat` de las
series, tendencias y comparaciones, o en `stats` de `region_stats`).

- **Desviación típica** (`std`): la de la población (Earth Engine `stdDev`), en la unidad de la variable.
- **Coeficiente de variación** (`cv`): 100 × desviación típica / media, **en %** (Pearson, 1896,
  [doi:10.1098/rsta.1896.0007](https://doi.org/10.1098/rsta.1896.0007)). Sirve para comparar la variabilidad de lugares
  o variables con medias distintas. Tiene sentido en variables con un cero verdadero y valores positivos
  (precipitación, NDVI de la vegetación, albedo, evapotranspiración), no con una media cercana a 0 (un índice en torno a
  0, una temperatura en °C): ahí se dispara y no significa nada. Donde la media es 0 no tiene valor. Con una media
  negativa sale negativo (σ / μ, como lo definió Pearson).

Las unidades de los resultados lo dicen: un coeficiente de variación está en `%` (`[%]` en las tablas y los ejes) y
los resultados con él citan a Pearson (1896).

```python
# Cuánto cambia de un año a otro la precipitación anual en cada píxel (coeficiente de variación entre años, en %),
# y su media, mediana y percentil 90 en el Parque Nacional de Sierra Nevada
mo.region_stats({'wdpa_id': 389011}, 'PRECIP', 'TerraClimate', '2001-01-01', '2020-12-31', metric='sum',
                temporal='annual', interannual='cv', stats=['mean', 'median', 'p90'])
# El coeficiente de variación del NDVI de los píxeles del parque en cada mes (su heterogeneidad espacial)
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Modis', '2020-01-01', '2020-12-31', stat='cv')
```

**Tamaño del píxel de las series.** Por defecto, el de los datos; en regiones grandes, uno mayor (10, 20, 50, 100...
m) para que la mayor tenga alrededor de un millón de píxeles: el Parque Nacional de Sierra Nevada con Sentinel-2 se
calcula con píxeles de 50 m. Se puede fijar con `scale` (metros).

### Una línea por año sobre los días del año

Una serie temporal de varios años se puede dibujar con **una línea por año** sobre los días del año (de enero a
diciembre), para comparar los años de un vistazo: cuándo llega y se va la nieve, qué verde está cada primavera, qué
verano fue el más caluroso. El año más reciente es la línea más oscura y gruesa, como los gráficos por día del año de
geemap (Wu, 2020); el CSV tiene el **año** y el **día del año** (1-366) del primer día de cada paso. Necesita un paso
más corto que un año (16 días, un mes o un día con imágenes). Cada línea es un año natural, así que una temporada que
cruza el año nuevo (la nieve de octubre a mayo) queda partida entre dos líneas. Con varios polígonos, el PNG dibuja los
cuatro primeros, un panel cada uno, y la app de Earth Engine un gráfico por cada uno; el CSV los tiene todos. El eje y
va según los datos, o según `ylim` (su mínimo y su máximo, p. ej. `ylim=(-1, 1)`). Para resumir los años en una sola
línea, ver el [perfil estacional](#perfil-estacional-de-una-o-dos-variables).

### Perfil estacional de una o dos variables

Las líneas de los años los comparan; el **perfil estacional** los resume: **una línea por variable**, el curso de un año
típico. Para cada paso del año (cada mes, cada periodo de 16 días o cada día del calendario), los valores de ese paso en
los años del periodo se reducen con una **métrica entre años** (`interannual`, con `doy`): p. ej. la mediana del NDVI
de cada mes de 2018-2024 es, para enero, la mediana de los 7 valores de enero, uno por año, y así cada mes. La métrica
la eliges tú:

- `mean`, `median`, `min`, `max` y los percentiles `pN` (`p25`, `p75`...; con interpolación lineal entre los dos años
  más cercanos, como `numpy.percentile`): el año típico, o su rango (mínimo y máximo, p25 y p75).
- `std`, la desviación típica **muestral** de los años (dividida por n − 1, mientras que las demás `std` de MonitorEO,
  las de Earth Engine, son de la población, divididas por n; necesita 2 años), y `cv`, el coeficiente de variación,
  100 × std / |media|, en % (necesita 2 años y una media distinta de 0): cuánto cambia cada paso del año de un año a
  otro (ver [Desviación típica y coeficiente de variación](#desviación-típica-y-coeficiente-de-variación)).

Así, un perfil reduce tres veces: `metric`, las imágenes de cada paso en cada píxel; `stat`, los píxeles de la región;
e `interannual`, los años. `metric='mean', stat='mean', interannual='median'` es, para cada mes, la mediana entre los
años de la media espacial de la media mensual.

**El paso del año** es lo que comparten los años:

- mensual (`step='monthly'`): el mes, de 1 a 12. Una temporada que empieza y termina en el mismo mes y cruza el año
  nuevo (un año hidrológico del 15 de octubre al 14 de octubre) tiene dos partes de ese mes en cada año, que se
  mantienen aparte: `10` (`Oct 1-14`) y `10-15` (`Oct 15-31`);
- 16 días (`step='16-day'`): el número del periodo de 16 días desde el 1 de enero (0 es del 1 al 16 de enero, 1 del 17
  de enero al 1 de febrero...), o desde el primer día de la temporada si la hay. Cuando el periodo empieza después de
  ese día (desde el 1 de enero con una temporada desde el 1 de noviembre), los pasos de su primer año empiezan en su
  primer día: cada uno va con el periodo más cercano de los demás años (el 1 de enero con el periodo del 4 de enero, 1
  de noviembre + 64 días);
- diario (`step='daily'`, los días con imágenes): el día del calendario (`MM-DD`), con los años que tienen imágenes ese
  día.

Cada paso se dibuja en un día del año (1-366, `doy`): un mes en el día de su primer día (la mediana de esos días en los
años, porque un año bisiesto los mueve un día); un periodo de 16 días en el de su primer día en un año de 365 días
(después del 31 de diciembre sigue desde el 1 de enero: un invierno desde el 1 de noviembre se dibuja de noviembre a
marzo, no en verano); un día del calendario en su día en un año bisiesto, para que el 29 de febrero (60) y el 1 de
marzo (61) queden aparte. Cada uno tiene su nombre (`label`, en inglés: `Jan` a `Dec`, o un día como `Jan 17`).
`n_years` dice cuántos años tuvieron valor en ese paso: el valor de pocos años dice menos de un año típico. Un paso sin
valor en ningún año se queda, vacío, con `n_years` 0. El eje x va de enero a diciembre, así que una temporada que cruza
el año nuevo (la nieve de octubre a mayo) empieza a la derecha del gráfico y termina a su izquierda. Los polígonos del
mismo nombre (un espacio protegido con varias figuras) quedan aparte: el segundo es `Sierra Nevada (2)`, como en el
visor de resultados.

**Dos variables, dos ejes y.** `other_variable` (y `other_sensor`, por defecto el de `other_collection` o el único que tenga; si no, el de la primera, y
`other_collection`, cuando varias colecciones la tienen: p. ej. `MODIS/061/MYD09A1`, el NDWI de MODIS de Aqua) añade una
segunda variable del catálogo en el **eje derecho**: p. ej. el NDSI y el NDVI, para ver cuándo se va la nieve y
reverdece la vegetación. Se calcula exactamente como la primera: la misma región, periodo, temporada, paso, métrica,
estadístico, filtros por píxel (`quality`), condiciones del área de estudio (`where`) y regla del tamaño del píxel (cada
variable con su propio píxel: `scale_m` en el CSV), con las reglas de su entrada del catálogo (la SCF y la CF solo
admiten la métrica `mean`, los días de nieve, SCD, la métrica `days`, y el día de deshielo, SMOD, la métrica `melt`). Es una variable del catálogo con fechas: ni una capa fija, ni datos de Earth Engine por su
ID (la primera variable sí puede serlo). Con `other_variable` y sin `interannual`, la métrica entre años es la mediana.
En el gráfico la primera variable es la línea azul, en el eje izquierdo, y la otra la línea roja, en el eje derecho,
cada título de eje del color de su línea, con los dos nombres en la leyenda.

Los filtros por píxel elegidos son los mismos para las dos variables, cada una como le corresponden: con el NDSI y el
NDVI, `quality={'snow': 'auto'}` deja la nieve en el NDSI, que la mide, y la quita del NDVI (ver
[Filtros por píxel](#filtros-por-píxel)); el README y el informe dan los píxeles descartados de cada una. Con la SCF o
la CF en el eje izquierdo, cuyos filtros son fijos, la variable del eje derecho toma los filtros elegidos: `quality`, o
los de por defecto, en Python, R, la línea de comandos y el servidor MCP; en el complemento de QGIS y la app de Earth
Engine, los marcados antes de elegir la SCF o la CF (sus propios filtros quedan en gris). El complemento de QGIS
aplica a cada eje los filtros elegidos sin el de lo que mide su variable, como `'auto'`, y la app de Earth Engine lo
hace en el eje derecho (el izquierdo toma los filtros del panel, que desmarca el de lo que mide su variable): el filtro
de nieve que el NDSI desmarca sigue quitando la nieve del NDVI del otro eje, también tras la SCF, la CF o datos por su
ID.

**Los ejes y**: por defecto, **cada eje se ajusta a su variable**: va del mínimo al máximo de los valores de esa
variable en el gráfico (con el pequeño margen del gráfico), sin forzar el 0, para que se vean los cambios
estacionales de cada una, sea cual sea su escala (p. ej. el NDSI de MODIS, la cobertura de nieve del NDSI de MOD10A1 y
MYD10A1, de 0 a 100, junto al NDVI). `ylim` y `other_ylim` fijan el mínimo y el máximo del eje izquierdo y del derecho
cuando los quieras, p. ej. `ylim=(-1, 1)` para comparar el mismo índice en varios gráficos.

**Qué da**: el gráfico (el PNG, un panel para cada uno de los cuatro primeros polígonos; la app de Earth Engine, un
gráfico por cada uno) y el CSV del perfil (lo que muestra el gráfico), una fila por polígono, variable y paso del año:
`region`, `variable` (su nombre y sensor, p. ej. `NDVI Sentinel-2`), `part` (el paso del año: `1`-`12`, `0`, `1`... o
`MM-DD`), `doy`, `label`, `value`, `n_years`, y cómo se calculó: `sensor`, `step`, `metric`, `stat`, `interannual`,
`unit` (la de la variable de la fila, en UDUNITS) y `scale_m`. Los valores de cada año siguen en el resultado (`rows`
en Python, cada uno con su `variable` cuando hay dos). Necesita un paso más corto que un año, y cita las referencias de
las dos variables.

```python
# La mediana de los años del NDSI (eje izquierdo) y el NDVI (eje derecho) mensuales de Sentinel-2 en el Parque
# Nacional de Sierra Nevada, 2018-2024: cuándo se va la nieve y reverdece la vegetación
mo.time_series({'wdpa_id': 389011}, 'NDSI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
               interannual='median', other_variable='NDVI', quality={'snow': 'auto'}, chart='ndsi_ndvi.png')
# Cuánto cambia el NDVI de cada mes de un año a otro (coeficiente de variación entre años, en %)
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='monthly', doy=True,
               interannual='cv')
```

## Mapas: agregación en el tiempo

Un mapa es la variable resumida en el tiempo en cada píxel, con `metric` (por defecto la mediana) y:

- `temporal='period'`: la métrica de todas las imágenes del periodo.
- `temporal='annual'`: la métrica de cada año y después, entre años, `interannual` (cualquier métrica: `mean`,
  `median`, `min`, `max`, `std`, `cv`, `pN`...). P. ej. `metric='max', temporal='annual', interannual='median'` es la
  mediana de los máximos anuales, y `metric='mean', temporal='annual', interannual='cv'`, cuánto cambia la media anual
  de un año a otro, en %.
- `temporal='monthly'`: lo mismo con cada mes.

Los mapas de una desviación típica o de un coeficiente de variación toman los colores de su propio rango (los
percentiles 1 y 99 del mapa: ver [Colores de los mapas](#colores-de-los-mapas)), no del de la variable; si Earth Engine
no puede calcularlo, de 0 a 100 % el coeficiente de variación y de 0 a la mitad del rango de la variable la desviación
típica.

Los mapas se obtienen de tres formas:

- **Teselas de Earth Engine** (`map_layer`): una URL XYZ para QGIS, Leaflet o cualquier visor. Valen unas horas y
  solo tienen colores, no valores.
- **GeoTIFF en el ordenador** (`download_image`): float32, NoData −9999, en el sistema de coordenadas UTM del centro
  de la región o, si abarca más de 40° de longitud, en EPSG:6933 (`crs='auto'`: ver
  [Proyección de los cálculos](#proyección-de-los-cálculos)), u otro (`crs='EPSG:25830'`), con el píxel de los datos o
  el de `resolution`. Earth Engine lo calcula por teselas, así que vale para regiones pequeñas o medianas (unos millones
  de píxeles).
- **GeoTIFF en Google Drive** (`export_image`): sin límite de tamaño ni de tiempo, para regiones grandes a
  resolución completa.

El mapa de una capa categórica (`ECOREGION`, `BIOME`) tiene el color de cada clase y la **leyenda** de las clases de la
región en lugar de una escala de colores, y su GeoTIFF, los códigos de las clases, con su nombre en el README
([ECOREGION y BIOME](#ecoregion-y-biome-ecorregiones-y-biomas)).

### Colores de los mapas

Un **cambio** (la pendiente de una tendencia, una diferencia entre periodos, una z) tiene una rampa simétrica en torno a 0:
de rojo (menos) a verde (más) o, en una **temperatura** (`LST`, `LST_NIGHT`, `TMEAN`, `TMIN`, `TMAX`), de azul (más frío) a rojo
(más cálido), los colores habituales de los mapas de calentamiento, que también distinguen quienes confunden el rojo y el
verde. En los aerosoles (`ARSL`), el albedo (`ALBEDO`) y la frecuencia de nubes (`CF`), cuyo aumento no es bueno ni malo por sí mismo, va de morado (menos) a
naranja (más).
En la clorofila del agua (`NDCI`, `Chl-a`), cuyo aumento suele ser un problema, va de azul (menos) a marrón (más), sin el verde
que se lee como una mejora.

Los **píxeles de la región sin datos** no llevan color: en una figura (`map_figure`) van en gris rayado, con «no data» y su
porcentaje de la región en la leyenda, y en una vista previa, en gris. En las teselas, en QGIS y en la app de Earth Engine se ve el
mapa de fondo. El resultado dice ese porcentaje y su causa posible (`no_data`): los filtros quitaron esos píxeles de todas las
imágenes, o ninguna imagen tiene ahí un valor. En una variable en la que no tener valor es un resultado (un píxel no quemado), la
leyenda dice «no value» y el gris va sin rayas. No se cuentan ni se pintan de gris los píxeles que dejan fuera las condiciones (`where`), ni los mapas de solo los píxeles
significativos, donde lo que falta no es un hueco de los datos.

La rampa de colores de cada mapa se **estira entre los percentiles 1 y 99 de sus propios valores en la región**: el
primer color para el 1 % de píxeles más bajo, el último para el 1 % más alto y, entre ellos, la rampa de la variable.
Así, unos pocos valores extremos (una nube que dejaron los filtros, la orilla de un embalse) no se llevan casi toda la
rampa, y cada mapa muestra sus propios contrastes (antes, los percentiles 5 y 95). Vale para
todos los mapas con una rampa de colores: las teselas y sus vistas previas (`map_layer`), las figuras (`map_figure`),
los mapas de tendencias (`trend_map`) y de comparaciones (`compare_map`), los colores de un GeoTIFF (`download_image` y
`download_comparison`: los de su vista previa, su README y su estilo de QGIS), los mapas de geemap, los de los informes,
el [visor de resultados](Visor-de-resultados) y la [app de Earth Engine](App-de-Earth-Engine). El color verdadero
mantiene por defecto sus percentiles 2 y 98, de las tres bandas juntas
([Color verdadero](#color-verdadero-rgb-de-las-imágenes)).

- **Todas las fechas, el mismo rango**: el mapa de cada paso de una serie (las fechas del mapa del
  [asistente](Asistente#mapas), el deslizador de tiempo de geemap) y cada fotograma de una animación (también en la app y
  en QGIS) toman por defecto una sola rampa para todos, para que un mismo color sea el mismo valor en todas las fechas y se
  puedan comparar. La de una animación y la del deslizador van **del menor de los percentiles 1 al mayor de los percentiles
  99 de todos los fotogramas**, así que un cambio brusco (una colada de lava, un incendio, una tala) se ve antes y después.
  Hasta la versión 0.3.175 era la del mapa de todo el periodo, que con más años después del cambio que antes dejaba casi
  todos los fotogramas de antes en el último color. La de las fechas del asistente sigue siendo la del mapa de todo el
  periodo. El límite de esta regla: un solo fotograma con nubes sin quitar, o con pocos píxeles, puede ensanchar el rango de
  todos; en ese caso da `vmin` y `vmax`, o unos `percentiles` más cerrados (`[5, 95]`).
  Para dar a cada fotograma su propio rango, de sus propios valores y escrito en su etiqueta o en el fotograma (se ven
  mejor los patrones de cada fecha, pero un mismo color ya no es el mismo valor en dos fechas): `same_colours=False`
  (`--own-colours` en la línea de órdenes, la casilla **Same colours in every frame** sin marcar en la app y en QGIS).
  `vmin` y `vmax` juntos siempre dan un mismo rango a todos. En el asistente, las fechas de una suma, un recuento o unos
  días mantienen cada una su propio rango (el de todo el periodo sería muchas veces mayor), y el color verdadero su
  propio estiramiento.
- **Simétricos en torno a 0**: la pendiente de Sen y la z de una tendencia, y la diferencia de dos periodos, van de −m a
  m, con m el mayor de |p1| y |p99|, para que el 0 (sin cambio) quede en el color del centro. Con un solo extremo dado
  (`vmin` o `vmax`), el otro es su simétrico en torno a 0.
- **Escala logarítmica de la clorofila**: la clorofila a del mar se reparte en varios órdenes de magnitud y su
  distribución es aproximadamente log-normal ([Campbell, 1995](https://doi.org/10.1029/95JC00458)): con una escala lineal,
  unas pocas aguas costeras muy ricas se llevan casi toda la rampa y el mar abierto queda de un solo color. En los mapas
  de la `Chl-a` de MODIS cuyo máximo es al menos 10 veces su mínimo (los dos por encima de 0), los colores van en
  **escala logarítmica**: multiplicar la concentración por un mismo número avanza lo mismo en la rampa. Cambian los
  colores, nunca los valores. La leyenda y el resultado lo dicen («on a logarithmic scale»; `log` en `stretch`), y el
  número en el centro de la barra es el que está a medio camino en esa escala (1 entre 0,1 y 10). Con un rango menor, con una
  `palette` tuya, en la desviación típica y el coeficiente de variación, en las diferencias y en las tendencias, la
  escala es lineal. En la `Chl-a` de Sentinel-2 también: su modelo puede dar valores negativos, que no tienen logaritmo.
  La paleta que da el resultado tiene entre 50 y 256 colores, separados por igual en valor, para que cualquier programa la pinte
  bien; por encima de unas 500 veces el mínimo, los valores más bajos tienen menos contraste del que les daría una escala
  logarítmica exacta (la barra de la leyenda lo muestra tal como es).
- **El azul de los índices de vegetación es solo para los valores por debajo de 0** (`NDVI`, `EVI`, `MSAVI2`, `LAI`, `CLre`,
  `CLreB7` y `WAVI`): el azul del comienzo de su rampa va del mínimo del mapa a 0, y de 0 (o del mínimo, si es mayor) al máximo la
  rampa va del marrón al verde oscuro. Un mapa sin valores negativos no tiene azul. Antes el azul era el color del valor más bajo
  de cada mapa, fuera cual fuera, y una colada de lava con un NDVI de 0,02 parecía un lago. El azul **no es una máscara de
  agua**: el agua suele tener un NDVI negativo, pero también lo tienen la nieve, las nubes que quedaron y algunas
  superficies oscuras, y el agua turbia o con algas puede tenerlo positivo. Para el agua están el `NDWI` y la
  [superficie por clase](#superficie-por-clase). La desviación típica y el coeficiente de variación de estos índices no
  tienen azul.
- **El `NDWI` de MODIS** (el de Gao, de la humedad de la vegetación) tiene la rampa del `LSWI`: la vegetación más seca es blanca o
  marrón, no azul.
- **La rampa de la clorofila** (`Chl-a` y `NDCI`) es *algae* de cmocean, de verde claro a verde muy oscuro ([Thyng et al.,
  2016](https://doi.org/10.5670/oceanog.2016.66)): su claridad baja siempre y a pasos parecidos, así que el orden se lee
  también sin distinguir el rojo del verde, o impreso en gris. La anterior iba de azul a naranja y a verde.
- **Escalas fijas**: la tau de una tendencia (de −1 a 1) y su p-valor (de 0 a 0,1); los mapas de clases (usos del suelo,
  `ECOREGION`, `BIOME`: el color de cada clase), las clases de severidad de incendios (dNBR, RdNBR) y el estilo del
  GeoTIFF del RBR. La SCF y la SCD siguen el estiramiento como cualquier otra variable: para la escala completa de la
  SCF, de 0 a 100 %, `vmin=0` y `vmax=100`.
- **Cómo cambiarlo**: `percentiles` (dos números, 0 ≤ bajo < alto ≤ 100: p. ej. `[2, 98]`; `[5, 95]` da más contraste,
  `[0, 100]` todo el rango) y `vmin` y `vmax`, los valores del primer y del último color (con uno solo de ellos, el otro
  extremo sale de su percentil; si ese extremo dado pasa del otro, p. ej. `vmin=0.9` en un mapa cuyo percentil 99 es
  0,8, es un error que lo dice: ver [Problemas frecuentes](Problemas-frecuentes#datos)). Son `percentiles=[2, 98]` en
  [Python](Python#los-colores-del-mapa), `percentiles = c(2, 98)` en [R](R#los-colores-de-los-mapas), `--percentiles 2
  98`, `--vmin` y `--vmax` en la [línea de órdenes](Línea-de-comandos#los-colores-de-los-mapas), `percentiles`, `vmin` y
  `vmax` en las herramientas del [servidor MCP](MCP#los-colores-de-los-mapas), el recuadro «Colours: percentiles … or
  min … max … Apply» sobre el mapa del [asistente](Asistente#los-colores-de-los-mapas) y **Colour range** en el [plugin
  de QGIS](QGIS#los-colores-de-los-mapas) y en las opciones del mapa de la [app de Earth
  Engine](App-de-Earth-Engine#los-colores-de-los-mapas).
- **Lo dice el resultado**: cada resultado con un mapa tiene `stretch`, cómo se estiraron sus colores: `method`
  (`percentiles`; `given`, `vmin` y `vmax`; `mixed`, uno de ellos; `catalog`; o `fixed`), `percentiles` y `text`. La
  leyenda, el README (p. ej. «Colours: 0.12 to 0.63: stretched between the percentiles 1 and 99 of the values of the
  map over the region»), los informes y el visor dicen el rango y cómo se calculó. Si Earth Engine no puede calcular los
  percentiles (las regiones grandes y los periodos largos se quedan sin memoria) o el mapa es rápido (`quick`), los
  colores van con el rango de la variable en el catálogo, y el resultado lo dice; en una animación o en los mapas de
  cada fecha, si falta en todos los fotogramas, el rango del catálogo para todos, y si solo algunos no tienen valores,
  `stretch` los enumera (`catalog_frames`, desde 1) y su texto lo dice.

```python
# la mediana del NDVI del verano entre sus percentiles 2 y 98, en vez de 1 y 99
mo.map_layer({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', percentiles=[2, 98])
# una animación con cada fotograma con sus propios colores, para ver los patrones de cada año (por defecto, los mismos en todos)
mo.timelapse({'wdpa_id': 389011}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', path='ndvi.gif', same_colours=False)
```

### Color verdadero (RGB) de las imágenes

El mapa de un índice dice *cuánto*, no *qué*. En una serie del NBR de Landsat de 1986-2026 que cae de golpe en
2005-2006, el mapa del NBR de 2006 muestra manchas rojas y verdes, pero no dice si son una zona quemada, suelo desnudo,
nieve, agua o nubes que dejaron los filtros. El **color verdadero** de las imágenes lo muestra como lo vería el ojo: la
reflectancia de superficie roja, verde y azul de las **mismas imágenes y píxeles** que el mapa de la variable (sensor,
periodo, temporada, filtros por píxel y condiciones de `where`), resumida con los mismos `metric`, `temporal` e
`interannual`:

```python
mo.map_layer(region, 'NBR', 'Landsat', '2006-01-01', '2006-12-31')   # el NBR de 2006
mo.rgb_map(region, 'NBR', 'Landsat', '2006-01-01', '2006-12-31')     # su color verdadero: mismas imágenes y píxeles
```

- **Métrica**: `median`, `mean` y los percentiles `pN` se calculan banda a banda; `max` y `min` dan los colores de la
  imagen en la que la variable es más alta o más baja en cada píxel (`qualityMosaic` de Earth Engine), para que sean los
  colores de una fecha y no una mezcla de las bandas más brillantes de varias (nubes, nieve). `sum`, `std`, `count` y
  `mode` no dan colores y se rechazan, también como métrica entre años (`interannual`).
- **Estiramiento**: las tres bandas se estiran **juntas**, entre el menor de sus percentiles 2 y el mayor de sus
  percentiles 98 en la región, para que los colores guarden su equilibrio (estirar cada banda por separado los
  teñiría); `percentiles` (p. ej. `[1, 99]`), `vmin` y `vmax` lo cambian. Cuando no se calcula (`quick`) o Earth
  Engine no puede calcularlo, la reflectancia de 0 a 0,3. Cada fecha tiene el suyo, de su propia reflectancia (las
  fechas del mapa del asistente, también).
- **Qué variables**: las de Sentinel-2 (bandas B4, B3 y B2) y Landsat (Collection 2 Level-2: SR_B3, SR_B2 y SR_B1 de
  Landsat 5 y 7; SR_B4, SR_B3 y SR_B2 de Landsat 8 y 9), y la frecuencia de nubes de MODIS (`MOD09GA` y `MYD09GA`:
  `sur_refl_b01`, `b04` y `b03`). No los demás productos de MODIS (`MOD13Q1`, el del NDVI y el EVI, no tiene banda
  verde), el clima, las capas fijas (elevación, pendiente, TWI, BIO, ecorregiones y biomas) ni el RBR y el RdNBR, que
  comparan dos periodos.
  `list_variables` y `describe_variable` lo dicen en `rgb`.
- **Unidad**: reflectancia de superficie, sin unidades (`[unitless]` en los textos, `1` en
  [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/) en los ficheros). Su GeoTIFF tiene tres bandas float32,
  `red`, `green` y `blue`, NoData −9999, en la misma rejilla que el GeoTIFF de la variable con los mismos argumentos.
- **Referencias**: las de sus datos (los conjuntos de datos de Earth Engine, los filtros por píxel, la región, Earth
  Engine y MonitorEO), no la fórmula de la variable, cuyos valores no muestra, salvo cuando la variable elige la imagen
  o los píxeles: con la métrica max o min, y los algoritmos de la SCF y la CF.

Es `rgb_map` (teselas) y `download_rgb` (GeoTIFF) en [Python](Python#color-verdadero-de-las-imágenes) y en el
[servidor MCP](MCP#herramientas), `monitoreo image --rgb` en la [línea de comandos](Línea-de-comandos#mapa-en-geotiff),
`mo_rgb_map()` y `mo_download_rgb()` en [R](R#4-mapas), y la lista **Layer** (**Index**, **True colour (RGB)** o
**Both**, el índice sobre su color verdadero) del [plugin de QGIS](QGIS#4-añadir-el-mapa), el
[asistente](Asistente#mapas) y la [app de Earth Engine](App-de-Earth-Engine#color-verdadero). Todavía no se puede
publicar en el [visor de resultados](Visor-de-resultados#1-calcular-los-resultados).

### Animaciones (timelapses)

Una animación muestra cómo cambia una variable a lo largo del periodo: **un fotograma por año, mes o 16 días** (en
Python, la línea de órdenes, el servidor MCP, QGIS y R, también por día con imágenes), cada uno la métrica de las
imágenes de su paso en cada píxel, como el mapa de ese paso. Por defecto todos los fotogramas tienen **los mismos
colores**, para poder compararlos: del menor de los percentiles 1 al mayor de los percentiles 99 de todos los
fotogramas (o los `percentiles` que indiques), o del mínimo al máximo (`vmin` y `vmax`). Así se ven los fotogramas de antes y
de después de una perturbación; si unas nubes sin quitar en un fotograma ensanchan el rango de todos, da `vmin` y `vmax`. Con `same_colours=False` (salvo que se den `vmin` y `vmax` a la vez),
cada fotograma tiene **sus propios colores**, estirados entre los percentiles de sus propios valores, con su rango
escrito en él y en el README ([Colores de los mapas](#colores-de-los-mapas)). Los píxeles de la región
sin datos en un paso (sin imágenes, o todos quitados por los filtros) quedan en **gris claro**, y los de fuera de la
región en blanco, con su contorno en negro. En cada fotograma del GIF van escritos su fecha, el título, la escala de
colores con su unidad y los créditos de los datos y de la región (todos, en las líneas que necesiten), y su README da la
fecha y las imágenes de cada fotograma. Un mapa de menos de 200 píxeles de ancho (una franja de terreno) va centrado en
un fotograma de 200 píxeles, en blanco a sus lados, para que quepan sus textos. Como mucho 120 fotogramas: para periodos
largos, un fotograma por año. Las capas fijas (elevación, pendiente, TWI, WorldClim, ecorregiones y biomas) no tienen
animación.

Earth Engine calcula los colores de cada fotograma en la misma malla (web Mercator, con tantos píxeles en su lado más
largo como el ancho o el alto de los fotogramas) y se unen en un GIF de un fotograma por segundo (`fps`; con ffmpeg, también un vídeo MP4: sin él, el GIF y una nota
que dice por qué), como los
timelapses de geemap (Wu, 2020). Los datos más finos que esos píxeles se calculan en ellos, y los más gruesos en sus
propios píxeles: el README da ese tamaño (*Pixel size of the computation*), unos 160 m para una región de 100 km de
ancho con 600 píxeles.

> Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. *Journal of Open Source
> Software*, 5(51), 2305. https://doi.org/10.21105/joss.02305

### Figuras de los mapas

Para un informe o un artículo, un mapa se convierte en una **figura** (PNG, PDF o SVG) como los mapas de cartoee de
geemap (Wu, 2020): el mapa que hace Earth Engine de la variable, con el contorno de la región, sobre sus **longitudes y
latitudes** (una retícula en grados), una **barra de escala** y una **flecha del norte**, su **escala de colores** con su
unidad (en una capa categórica, la **leyenda** de sus clases en la región: las 11 primeras y cuántas más), los píxeles sin
datos en gris rayado con su porcentaje, un título y, al pie, los **créditos** de los datos y la **cita de MonitorEO**. Se dibuja en coordenadas
geográficas con el aspecto de su latitud media, para que las formas y la barra de escala sean correctas en el centro del
mapa. En QGIS, lo mismo es una **composición de impresión** del mapa de su lienzo, que se puede editar antes de
exportarla.

## Filtros por píxel

Por defecto se quitan los píxeles con **nubes** (y sus sombras), **agua**, **nieve** y, donde hay banda de calidad
para ello (Landsat 8 y 9, y el NDVI, EVI y LAI de MODIS), **aerosoles**; con las variables que miden
agua (NDWI, Chl-a, NDCI, WAVI), el agua se queda. Se cambian con `quality`:

```python
quality={'snow': False}                       # dejar la nieve
quality={'water': 'auto', 'snow': 'auto'}     # 'auto': desactivado en las variables que lo miden
quality={'cloud_score': None}                 # nubes de Sentinel-2 con la máscara SCL
quality={'scene_clouds': 20}                  # solo escenas con menos del 20 % de nubes
quality={'topographic': True}                 # Landsat: corrección topográfica (ver abajo)
quality={'snow_ndsi': 0.4}                    # nieve también por su NDSI (Sentinel-2 y Landsat, ver abajo)
quality={'water': 'permanent'}                # el agua permanente del JRC, no la marcada en cada imagen (ver abajo)
quality={'water': 'qa'}                       # el agua marcada en cada imagen (por defecto en casi todas las variables; también en la severidad)
quality={'harmonize': False}                  # Landsat 5 y 7 tal cual, no como Landsat 8 y 9 (ver abajo)
quality={'landsat7': True}                    # también Landsat 7 después de 2003, con sus franjas (ver abajo)
quality={'landsat7': 'fill'}                  # solo en los pasos que los demás ven en menos del 80 % de la región
```

- Las nubes de Sentinel-2 se quitan con [Cloud Score+](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_CLOUD_SCORE_PLUS_V1_S2_HARMONIZED)
  (`cloud_score`: un píxel es claro si su puntuación es al menos 0,6). Con `None` se usa la clasificación SCL de
  Sentinel-2.
- **Cuidado con las variables que miden lo que quita un filtro**: el NDSI mide la nieve, el NDWI, la Chl-a y el
  NDCI miden el agua, y el WAVI la vegetación en el agua y a su alrededor. El filtro de agua está desactivado
  por defecto en las cuatro últimas, en todas las herramientas (hasta la versión 0.3.170 del paquete estaba activado en la
  línea de comandos y en Python, R y el servidor MCP, con un aviso), y `{'water': True}` lo activa. Con el NDSI, desactiva el
  de nieve (`{'snow': False}` o `'auto'`). El filtro de aerosoles de Landsat también quita el agua libre: desactívalo también con el
  [NDWI](#ndwi-índice-de-agua-de-diferencia-normalizada) de Landsat. Si alguno de esos filtros está activado, el resultado lo avisa en sus advertencias (la línea de comandos, el servidor
  MCP, el asistente y los paquetes de Python y R); el complemento de QGIS y la app de Earth Engine los desactivan solos.
- **El filtro de aerosoles de Landsat solo existe para Landsat 8 y 9** (`SR_QA_AEROSOL`,
  [Vermote et al., 2016](https://doi.org/10.1016/j.rse.2016.04.008)): Landsat 5 y 7 no tienen esa banda. Además de los días
  con calima, toma por calima algunas cubiertas, en algunos sitios en casi todas las imágenes: invernaderos, salinas, agua
  libre, laderas en sombra. Así, una comparación de Landsat 5 o 7 con 8 o 9 puede estar hecha con píxeles
  distintos. Las series temporales, las tendencias de las tablas, la recuperación, las anomalías y las comparaciones de periodos avisan
  cuando los pasos de Landsat 8 y 9 ven de media más de 3 puntos menos de la región que los de Landsat 5 y 7 (una convención).
  Repite entonces el análisis sin el filtro (`{'aerosols': False}`, `--no-aerosols`) y mira si el resultado se mantiene; si
  difieren, da los dos. Entre 1985–1994 y 2015–2024, el cambio de los veranos fue:

  | | Con el filtro | Sin él | Región que ven Landsat 8 y 9, con y sin él |
  |---|---|---|---|
  | Albedo, El Ejido | +0,092 | +0,082 | 94 % y 98 % |
  | NDVI, El Ejido | −0,051 | −0,043 | 94 % y 98 % |
  | NDVI, Picos de Europa | +0,080 | +0,061 | 86 % y 90 % |

  En los otros seis sitios probados no hubo aviso, pero que no lo haya no significa que no haya efecto: en Alcornocales el NDVI cambió
  +0,042 con el filtro y +0,038 sin él, y la región vista era la misma. En Doñana (+0,024 y +0,022), Tabernas, Sierra Nevada, Baza y
  La Mancha los dos fueron casi iguales.

  Si conviene usar el filtro no tiene una respuesta única, así que sigue activado por defecto y el aviso pide probar de las dos formas. A
  favor: las observaciones que quita se alejan más que las demás del verano habitual de su píxel (de media, en los ocho sitios; ese verano
  habitual era el de las observaciones no quitadas, lo que favorece algo al filtro). En contra: en los veranos de 2014 a 2019, que vieron a la vez Landsat 7
  (sin el filtro) y Landsat 8, el NDVI de los dos se parecía menos con el filtro que sin él en Picos de Europa (0,070 y 0,048 de
  diferencia), Alcornocales (0,023 y 0,019) y Doñana (0,017 y 0,015), más en El Ejido (0,018 y 0,024), y lo mismo en los otros
  cuatro; en Picos, por los píxeles perdidos, porque en los mismos píxeles los dos daban 0,009. Con `landsat7: true` los pasos con
  imágenes de los dos grupos no cuentan para el aviso, así que tiene menos que comparar. Los mapas no tienen este aviso, porque no
  calculan la cobertura de cada paso.
- **Píxeles saturados** (Landsat, siempre): sobre una superficie muy brillante un detector llega a su máximo y su valor deja de ser el
  de la superficie ([Karnieli et al., 2004](https://doi.org/10.1016/j.jag.2004.04.001)). Pasa sobre todo en Landsat 5 y 7, cuyos
  detectores son de 8 bits, y la banda `QA_RADSAT` del producto lo dice, banda a banda. MonitorEO quita, sean cuales sean los filtros,
  los píxeles con una banda de la fórmula saturada o con una reflectancia mayor que 1. No lo hace en el NDSI, la SCF, el SCD, el SMOD ni el
  albedo, donde los píxeles saturados son la propia nieve: por encima de 2000 m en Sierra Nevada bajaría el albedo medio de los inviernos
  de 0,66 a 0,31. A cambio, el albedo de Landsat 5 y 7 sobre superficies muy brillantes (nieve, yeso, plástico) puede ser demasiado
  alto, incluso mayor que 1. Quitar píxeles brillantes tampoco es neutro: donde el suelo satura a menudo, como en las dunas de yeso o los
  invernaderos, quedan las fechas y los píxeles menos brillantes.
- **Escenas defectuosas de Landsat 5** (siempre): del **21 de agosto al 18 de octubre de 2001** y del **29 de enero al 30 de abril de
  2002**, el obturador de calibración de Landsat 5 iba a menudo desacompasado con su espejo y se ve en las imágenes de todo el mundo: dos
  franjas anchas de rayas oscuras, en todas las bandas
  ([USGS](https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies)). La banda térmica da temperaturas de −100 u 80 ºC, y
  la máscara de nubes, que la usa ([Zhu y Woodcock, 2012](https://doi.org/10.1016/j.rse.2011.10.028)), también falla: el 5 de abril de 2002
  una nube cubría todo Monfragüe y `QA_PIXEL` lo daba por despejado. Por eso no se usan las escenas de Landsat 5 de esos dos periodos ni
  las que USGS marca (`SENSOR_ANOMALIES` = `SHUTTER_INTRUSION`); quedan las de Landsat 7, así que hay menos imágenes esos meses.
  Un periodo con algún día de esos dos periodos da un aviso, en todas las herramientas; en la nieve y el albedo, dice que
  algunas imágenes pueden tener las rayas.
  - En el **NDSI, la SCF, el SCD, el SMOD y el albedo**, que necesitan todas las fechas posibles, solo se quitan las marcadas y las del 5 de
    abril de 2002: en Sierra Nevada el último día de nieve de 2002 es así el 117, y sería el 76 sin los dos periodos (114 con MODIS).
    Alguna de sus escenas de esos meses puede tener las rayas: mira esos años con cautela.
  - **Cómo se han fechado**: USGS marca solo escenas de marzo a mayo de 2002. MonitorEO comparó la temperatura de hasta 20 escenas al día de todo
    el mundo, con menos de un 10 % de nubes, con la de ERA5-Land: fallaba el 28 % en el primer periodo y el 54 % en el segundo, frente al
    0,3 % en Landsat 7. Se pierden, por tanto, también escenas buenas.
  - **Lo que no cubre**: días sueltos de mayo de 2001 a enero de 2002 (el peor, el 19 de noviembre), en torno a un 6 % de las escenas de julio y
    principios de agosto de 2001, un 3 % de las de 1992 y un 6 % de las de la primavera de 1984. Comprueba los valores extremos de Landsat 5 de esas fechas.
- **Nieve por su NDSI** (`snow_ndsi`, desactivado por defecto): con el filtro de nieve activado, cada imagen de
  Sentinel-2 y Landsat pierde además los píxeles cuyo NDSI (verde e infrarrojo de onda corta,
  [Hall et al., 1995](https://doi.org/10.1016/0034-4257(95)00137-P)) es ese número o más, p. ej. 0,4: los restos y
  bordes de nieve que no marca su banda de calidad (SCL, QA_PIXEL). Una sola imagen de junio con restos de nieve basta
  para disparar la desviación típica o el mínimo de un índice de humedad (NDMI, LSWI) en montaña. En la línea de
  órdenes, `--snow-ndsi 0.4`; en QGIS y en la app de Earth Engine, la casilla **Snow also by its NDSI ≥ 0.4** (QGIS) o **nieve también por su NDSI ≥ 0,4** (app). No
  sirve para MODIS ni para los datos por su ID, ni tiene sentido con el NDSI, la SCF, los SCD o el SMOD, que miden la nieve; no se
  aplica a las variables que miden agua (NDWI, Chl-a, NDCI, WAVI), porque el agua libre también tiene un NDSI alto.
- **Agua permanente** (`{'water': 'permanent'}`): en lugar del agua que marca la banda de calidad de cada imagen
  (QA_PIXEL de Landsat, SCL de Sentinel-2), quita el agua permanente del
  [JRC Global Surface Water](https://developers.google.com/earth-engine/datasets/catalog/JRC_GSW1_4_GlobalSurfaceWater)
  ([Pekel et al., 2016](https://doi.org/10.1038/nature20584)): los píxeles donde se vio agua en al menos el 50 % de
  las observaciones de 1984 a 2021. La marca de cada imagen confunde las superficies oscuras con agua: tras el incendio
  de Lanjarón de 2005, Landsat 5 marcó como agua 442 de las 3384 ha quemadas. La severidad de incendios la usa siempre
  que el filtro de agua está activado, y conviene usarla en cualquier otro análisis de un área quemada (series, mapas,
  tendencias, recuperación, anomalías). Por eso el filtro de agua tiene tres estados en todos los análisis y
  herramientas: el agua marcada en cada imagen (`'qa'`, el estado por defecto de casi todas las variables, y `True`), el agua permanente
  (`'permanent'`, el estado por defecto de la severidad de incendios) y ninguna (`False` u `'off'`, el estado por defecto de las variables que miden agua). En la línea de
  órdenes, `--water qa|permanent|off`; en el plugin de QGIS, la lista **Water** bajo las casillas de los filtros (su
  primer elemento es el estado por defecto de cada análisis); en la app de Earth Engine, la lista **agua:** junto a
  ellas; en la app de campo, **Agua que se quita**. `{'water': 'qa'}` da a la severidad de incendios las marcas de
  cada imagen, como antes de la v0.3.77; los parámetros de un análisis (`.parameters.json`) guardan el estado.
- **El agua de MODIS** (NDVI, EVI, LSWI, RdNBR y LAI): estos productos no dicen dónde vio agua cada imagen, sino una clase de
  tierra y agua de un mapa tosco, que llama *orilla* o *agua somera* a mucha tierra seca: en la primavera de 2023, al 54 % de
  Monfragüe, al 57 % de Doñana y al 66 % de El Teide, un volcán sin lagos ([guía de MOD13](https://lpdaac.usgs.gov/documents/621/MOD13_User_Guide_V61.pdf)).
  Por eso el filtro mira además cuántas veces vio agua Landsat en cada píxel de MODIS (la ocurrencia media del JRC Global Surface Water, y 100 % en el océano de la máscara de agua del DEM de Copernicus, porque el JRC da 0 % a mares someros como el Gran Banco de las Bahamas):

  | Clase del producto | Se quita si el JRC vio agua en |
  |---|---|
  | Tierra; orillas | el 50 % o más de las observaciones |
  | Océano somero, agua interior somera, agua efímera (en el LAI, agua dulce) | el 10 % o más |
  | Agua interior profunda, océano moderado o profundo (en el LAI, océano) | siempre |

  En 14 espacios protegidos de España (primavera de 2023), frente a la tierra de [ESA WorldCover](https://doi.org/10.5281/zenodo.7254221),
  conserva el 99 % de los píxeles de tierra, y el 21 % de los que tienen la mitad o más de agua (se queda más agua que antes). Antes (hasta el paquete 0.3.172) solo se quedaba la
  clase tierra: el 66 % de la tierra y el 8 % del agua. El NDVI medio cambia más donde la tierra quitada era distinta: de 0,20 a
  0,16 en El Teide, de 0,39 a 0,37 en Doñana y de 0,53 a 0,54 en Monfragüe. **No mezcles valores de las dos versiones en una serie.**
  Límites: el 10 % es una elección nuestra (del 1 al 25 % los resultados son casi iguales); en las Islas Atlánticas aún pierde una quinta parte de la tierra, estrecha frente al píxel; la ocurrencia es la de 1984 a 2021, no la de
  cada fecha, así que la marisma de Doñana se queda también cuando está inundada, y su NDVI es entonces el de plantas y agua juntas. La nieve de MODIS (SCF) tiene
  su propia máscara de agua, ya en el producto, que aquí no se puede corregir.
- **Landsat 5 y 7 armonizados** (`{'harmonize': True}`, activado por defecto): los sensores de Landsat 5 (TM) y 7
  (ETM+) ven la misma superficie con otras reflectancias que el de Landsat 8 y 9 (OLI), de bandas más estrechas: su
  NDVI es más alto, también en la Collection 2 (de media en tierra, el de OLI supera en 0,031 al de ETM+, y el de ETM+
  en 0,015 al de TM). En una serie de 1985 a 2025 eso es un salto en 2013 que una tendencia toma por un cambio. Por
  eso, por defecto, cada banda de reflectancia de Landsat 5 y 7 se convierte en la de OLI antes de calcular la
  variable, con funciones que MonitorEO ajustó en la Collection 2: una para Landsat 7 (de ETM+ a OLI; por ejemplo,
  OLI = 0,0048 + 1,0225 × NIR de ETM+) y otra para Landsat 5 (de TM a OLI); Landsat 8 y 9 no cambian. Se ajustaron con el
  método de [Roy et al., 2016](https://doi.org/10.1016/j.rse.2015.12.024), con imágenes de dos satélites que tomaron
  el mismo terreno con un día de diferencia donde se solapan las pasadas de órbitas vecinas: 6853 pares de ETM+ y OLI
  (2013–2016) y 9775 de TM y ETM+ (1999–2011), en puntos al azar de los 14 biomas de la Tierra ponderados por su
  superficie de tierra, por eje mayor reducido ([Warton et al., 2006](https://doi.org/10.1017/S1464793106007007)), que
  trata igual a los dos sensores. Con ellas, el NDVI de Landsat 7 difiere del de Landsat 8 en 0,003 de media (en torno
  a 0,01 como mucho en cualquier bioma), y el de Landsat 5 del de Landsat 7 en 0,001; la carpeta
  [harmonization](https://github.com/monitoreo-obsnev/monitoreo/tree/main/harmonization) del repositorio tiene la
  muestra, el ajuste y su validación. Hasta la v0.3.103 eran las propias funciones de ETM+ a OLI de Roy et al. (2016),
  ajustadas con datos procesados antes de la Collection 2, cuyas pendientes (0,85 a 0,91) bajaban el dNBR de un
  incendio en torno a un 15 %. Se aplica a las variables de Landsat que se calculan con su reflectancia, también al
  NBR de la severidad de incendios: el dNBR de un incendio entre imágenes de Landsat 5 o 7 es algo menor que sin ella
  (en un ejemplo, 0,62 en vez de 0,64), como lo vería Landsat 8. El TM cambió a lo largo de su vida: la diferencia de
  NDVI entre ETM+ y TM creció de unas 0,007 en 1999 a 0,021 en 2011, y una sola función para todo el periodo deja unas
  −0,008 en 1999 y +0,004 en 2011 (antes de 1999 no hay ETM+ con el que comprobarlo). Tampoco se comprobó la función
  de Landsat 7 después de 2016 (sus imágenes después de 2003 se usan con **Also Landsat 7 after 2003**), cuando su
  órbita derivó. No se aplica a la LST, la SCF, el SCD, el SMOD ni la CF, ni al NDWI ni al NDSI, que miden agua y
  nieve: los píxeles de agua y de nieve quedaron fuera de la muestra de las funciones; sobre la reflectancia oscura
  del agua libre un error pequeño de una función es un cambio grande del NDWI (el del agua libre, 0,33, pasaría a 0,25
  o menos), y sobre la brillante de la nieve lleva el NDSI al otro lado de su umbral de nieve (unos 0,4; el de la SCF,
  el SCD y el SMOD de Landsat es 0,35). Para usar la reflectancia de cada sensor tal cual, `{'harmonize': False}`; en
  la línea de órdenes, `--no-harmonize`; en QGIS y en la app de Earth Engine, desmarca la casilla **Harmonize Landsat
  5 and 7 with Landsat 8 and 9 (Collection 2)**. La diferencia entre un área quemada y su control (las dos con los
  mismos sensores) no la necesita; la tendencia de un área a lo largo del cambio de sensor, sí. Cuando una variable de
  Landsat sin armonizar (las que no pueden tenerla, como la nieve, o cualquiera con `{'harmonize': False}`) toma sus
  valores de Landsat 5 o 7 y de Landsat 8 o 9, en un periodo con imágenes de los dos (uno que cruza 2013, o cualquiera
  después de 2013 con Landsat 7 después de 2003) o en los dos periodos de una comparación (uno antes y otro después),
  el resultado lo avisa en sus advertencias: parte del cambio puede venir del cambio de sensor y no de la superficie.
  Por ejemplo, el NDSI o la SCF de 1985 a 2025: el aviso no impide el cálculo, pero una tendencia con un salto en 2013
  hay que leerla con cuidado (compara, por ejemplo, las tendencias de antes y de después de 2013). No avisa de los
  recuentos de imágenes (`image_count`, métrica `count`), que no leen la reflectancia.
- **Landsat 7 después de 2003** (`{'landsat7': True}`, desactivado por defecto): MonitorEO usa Landsat 7 solo hasta el
  2003-05-31, cuando falló el corrector de líneas de barrido de su sensor; desde entonces cada imagen tiene franjas sin
  datos (en torno al 22 % de la escena). Con `landsat7` se usan también sus imágenes posteriores: más imágenes en
  lugares nubosos, e imágenes del 2012-05-05 al 2013-03-18, entre la última de Landsat 5 y la primera de Landsat 8, un
  periodo que sin ella no tiene datos (las herramientas lo rechazan y lo dicen). En la línea de órdenes, `--landsat7`;
  en QGIS y en la app de Earth Engine, la casilla **Also Landsat 7 after 2003**. Las franjas bajan los píxeles válidos
  de cada paso: úsala con la cobertura mínima. Con `{'landsat7': 'gap'}` (en la línea de órdenes, `--landsat7-gap`; en
  QGIS y en la app de Earth Engine, también la casilla **Only in the gap between Landsat 5 and 8**), solo sus imágenes
  del 2011-11-18 al 2013-03-17, cuando Landsat 5 ya había dejado sus adquisiciones regulares y Landsat 8 no había
  empezado: las series de los demás años siguen con Landsat 5, 8 y 9 solos. Con `{'landsat7': 'fill'}`
  (`--landsat7-fill`; en QGIS, la casilla **Only in the steps with few images**), solo en los pasos (años, temporadas,
  meses) que Landsat 5, 8 y 9 ven en menos del 80 % de lo que ve el mejor paso de la región, sea cual sea el año, y
  siempre que Landsat 7 vea más (en un mapa de un solo paso, en menos del 80 % de la región entera), y en los años y las temporadas
  con datos en pocos de sus días (ver **Años y temporadas vistos solo unos días**): el hueco real de Landsat no es solo el de 2012, porque Landsat 5 tomó pocas imágenes
  algunos veranos. En los pinares de la Sierra de Baza (julio y agosto) rellena 2008 (del 49 al 100 %), 2012 (del 0 al
  100 %) y 2011 (del 0 al 18 %, que después queda fuera por su cobertura), y los demás años no cambian. El resultado
  dice qué pasos ha rellenado y cuánto. Cuesta una consulta más a Earth Engine, la de la cobertura de cada paso, y los
  pasos elegidos dependen de la región: `gap` da las mismas imágenes en todas. Todo resultado con imágenes de Landsat 7
  posteriores al 2003-05-31 avisa de sus franjas y de sus días, y cita a
  [Roy et al. (2016)](https://doi.org/10.1016/j.rse.2015.12.024), que compararon la reflectancia y el NDVI de ETM+
  (Landsat 7) y OLI (Landsat 8): no son iguales, así que armonízalas donde se pueda (activado por defecto). Con la `LST`,
  `fill` acaba con 2019, porque desde entonces Landsat 7 pasa cada vez más temprano (ver
  [La hora de las imágenes de Landsat](#lst-temperatura-de-la-superficie)); `True` sigue usando sus imágenes posteriores, con un
  aviso.
- **Pasos que ven solo parte de la región** (desde el paquete 0.3.171). Un año con una sola imagen, o un mes con nubes o
  nieve, da el valor de los píxeles que se ven, y esos píxeles no son una muestra al azar: pueden ser los más secos o
  los más verdes. En los pinares de la Sierra de Baza, julio y agosto de 2008 tienen una sola imagen de Landsat 5, que ve
  el 49 % de los pinos, la mitad más húmeda: el LSWI de la región salía 0,081 (z = +0,68), un año húmedo; con toda la
  región vista por Landsat 7 es 0,047 (z = −1,2), uno seco. Por eso:
  - `anomalies`, `trend_table`, `compare_series` y `recovery_metrics` **dejan fuera** los pasos con datos en menos del
    80 % de lo que ve el **mejor paso** de cada región, con un aviso que los nombra y su cobertura. Se compara con el
    mejor paso, no con todos los píxeles, para que el mar, el agua o la sombra, que nunca tienen dato, no cuenten.
  - `time_series` los conserva y **solo avisa**: no compares su valor con el de los demás. Sus filas (y el CSV) llevan
    `low_coverage` 1, y las gráficas pintan huecos sus puntos.
  - El aviso **nombra el filtro de píxeles** que más región quita en el paso más bajo, cuánta tendría datos sin él y cómo
    desactivarlo. Es solo el del paso más bajo (una petición más a Earth Engine): los demás pueden tener otra causa. Sobre la
    lava de La Palma de 2021, los veranos de 2022 a 2026 conservan del 34 al 53 % de los píxeles de la LST de Landsat, porque
    el filtro de agua toma la roca oscura por agua (la prueba del agua de
    [Zhu y Woodcock, 2012](https://doi.org/10.1016/j.rse.2011.10.028), el origen de la banda de calidad de Landsat, busca un NDVI bajo y un infrarrojo cercano oscuro); con
    `--water permanent`, que solo quita el agua permanente, los conservan todos, y el verano de 2022 pasa de 47,5 a 49,5 °C
    (31 de diciembre de 2026). El aviso solo cuenta píxeles: si el filtro acierta en tu región lo decides tú.
  - `partial_steps`, en la respuesta, tiene la lista: región, paso, cobertura, imágenes, satélites y si se dejó fuera.
  - Un paso **sin ninguna imagen sobre la región** se nombra siempre, también en los mapas de tendencia y de
    comparación, aunque la colección tenga imágenes de otros sitios en esos días. Con varias regiones, el aviso dice
    cuál se queda sin datos en cada paso. Dos regiones con el mismo nombre se numeran: `Baza`, `Baza (2)`.
  - Donde un píxel sin dato puede ser un resultado y no un hueco (el día de fusión de la nieve, SMOD; la fecha de
    incendio, BURNDATE; el agua de cada imagen, la Chl-a de Sentinel-2, que encoge con el embalse en un año seco; el estadístico `count`; los datos por su ID), no se deja nada fuera: solo se avisa.

  `min_coverage` cambia el umbral: un número es una fracción de **todos** los píxeles de la región (p. ej. 0,5), y 0 los
  conserva todos. En la línea de órdenes, `--min-coverage`; en QGIS y en la app de Earth Engine, **Minimum coverage**; la
  app de campo usa el valor por defecto. En las series temporales y su exportación, con un número, los pasos por debajo
  se quedan sin valor. Los píxeles de la región son los que dejan las condiciones de **where** y la máscara de
  cubiertas. Una condición de where sobre Landsat en 2012-2013 necesita su propio `landsat7`.

  **El 80 % es un convenio de MonitorEO, no una prueba estadística**, y es exigente con los pasos cortos en montaña. En
  una prueba con el NDVI medio mensual (30 de diciembre de 2026) dejaba fuera el 64 % de los meses con valor de Landsat en
  la alta Sierra Nevada, el 88 % en Picos de Europa y el 22 % en Doñana (2003-2024), y con Sentinel-2 (2018-2024), el 33,
  el 26 y el 5 %; con un valor por año de Landsat, el 5, el 33 y el 0 %. Cuando quita más de la mitad de los pasos, el
  aviso lo dice y sugiere lo que el análisis aún no usa: un paso más largo (un valor por año, con una temporada), una cobertura
  menor o los píxeles comunes. **Si la cobertura salta en una fecha** (todos los pasos que quedan fuera están al mismo lado de
  ella, con al menos 3 años a cada lado), la causa rara vez son las nubes, sino un cambio de las imágenes, de su procesado o
  de lo que quitan los filtros de píxeles: el aviso da la fecha y sugiere primero los píxeles comunes. Corrigen qué píxeles se ven, no un cambio de sus
  valores: mira si la serie también salta ahí. Y si un filtro empezó a quitar una parte del terreno (la lava de La Palma,
  tomada por agua), corrige el filtro: con los píxeles comunes ese cambio no se ve.
  Los resultados de estos análisis cambian respecto a los de versiones anteriores, que se repiten con `min_coverage=0`
  (salvo los de una recuperación anual con años sin valor: ver Recuperación).
- **Años y temporadas vistos solo unos días.** La cobertura dice cuánta región se ve, no **cuándo**. El verano de 2011 de El Ejido
  tiene imágenes de Landsat solo el 19 y el 28 de junio: su cobertura es del 97 %, pero su albedo es el de junio, más bajo que el
  del verano entero, y parecía una caída. Por eso, en los pasos de un año o de una temporada de 59 días o más de Landsat, Sentinel-2 y
  ECOSTRESS, MonitorEO mira el primer y el último día con datos (después de los filtros; la mediana de los píxeles de la región, en una muestra
  de ellos) y avisa si entre los dos hay **menos de la mitad de los días que abarca el mejor paso** de la región:
  - El aviso nombra el paso y sus fechas: «2011 (2011-06-19 to 2011-06-28, 10 of its 92 days)». Su punto sale hueco, su fila lleva
    `low_coverage` 1 y `partial_steps` tiene `data_from` y `data_to`.
  - El paso **conserva su valor** en todos los análisis, también en las tendencias: decide tú si lo quitas. No cuenta para el
    paso más alto y el más bajo de una serie (Asistente y servidor MCP) ni para las cifras clave de la superficie por clase. También con `min_coverage` 0.
  - Con Landsat después de 2003, prueba `{'landsat7': 'fill'}`: en El Ejido, el verano de 2011 pasa de 10 a 66 de sus 92 días, y su
    albedo de 0,298 a 0,308: sigue por debajo del de 2010 (0,335, o 0,320 si Landsat 7 también
    completa 2010), así que el aviso no dice que la bajada sea falsa, sino que con esas
    dos fechas no se podía saber.
  - Si ni el mejor paso llega a la mitad de sus días (la nieve tapa el suelo medio año), no se nombra ninguno: un aviso dice que
    todos los valores son de una parte del año, y `fill` no rellena ninguno por sus días.
  - Si Earth Engine no puede calcular esos días (una región muy grande), un aviso lo dice: que no se nombre ningún año no significa entonces que estén bien.

  **La mitad es un convenio, no una prueba estadística.** En una simulación (1 de enero de 2027: albedo, NDVI y LST de Landsat, 2014-2026, en cinco
  sitios de España, quitando fechas al azar), el error del valor de un verano, en desviaciones típicas entre años, era de 1,7 con menos del
  10 % de los días, 1,0 con un 25-40 % y 0,8 con un 40 % o más, donde ya no bajaba. No todo paso nombrado está mal: contando también primaveras
  y años enteros, 6 de cada 10 se alejaban más de una desviación típica, y también 3 de cada 10 de los no nombrados. La simulación probó la parte de los
  días del propio paso, no la regla relativa al mejor. **Lo que no ve:** dos fechas en los dos extremos
  de la temporada, sin ninguna en medio; los meses y los periodos de 16 días; ni el mapa o los estadísticos de un solo periodo.
- **Píxeles comunes** (`common_pixels`, desactivado; `--common-pixels`, **Compare common pixels**): otra forma de comparar
  pasos que ven partes distintas, en los mismos cuatro análisis. A cada píxel se le resta **su propia media** en los
  pasos de la referencia de la misma parte del año (en las tendencias, en todos los años), se promedia la región y se le
  suma la media regional de esas medias. Así un paso que solo ve la parte húmeda del pinar se compara con esa parte. Es
  el método de las anomalías de las series de temperatura con huecos
  ([Jones, 1994](https://doi.org/10.1175/1520-0442(1994)007%3C1794:HSATVA%3E2.0.CO;2)). Un píxel necesita valor en la mitad de los pasos de la referencia.
  Solo con la media de la región (`stat='mean'`) y pasos de 16 días, mes o año. No quita el filtro de cobertura: para
  conservar los pasos parciales, dale `min_coverage=0`. **Corrige qué píxeles se ven, no lo que no se ve**: en Baza, 2008
  pasa de 0,081 a 0,064 (z = −0,23), en la dirección buena pero lejos del 0,047 de la región entera, porque la mitad que
  no se veía se secó más. Si hay imágenes, rellenar (`fill`) es mejor que corregir.
- **Puntos huecos**: las filas (y el CSV) dan siempre la cobertura de cada paso (`coverage`, de 0 a 1), y las gráficas de
  las series, los días del año, las tendencias y las anomalías pintan **huecos** los puntos (o las barras) con datos en
  menos de la mitad de la región, o que nombra el aviso de los pasos parciales (`low_coverage`: menos del 80 % de lo que ve
  su mejor paso, o pocos de los días de un año o de una temporada); es un convenio para mirar esos pasos con cuidado, y en una región con mar o con otros
  píxeles que nunca tienen dato pueden salir huecos todos. Son **círculos**: un **rombo** hueco es otro caso, un paso que
  corta el periodo o con una parte de sus días o imágenes (`partial`), sea cual sea su cobertura.
- **Resultados de una parte pequeña de la región**: cuando ningún paso ve más del 80 % de la región, o más de la mitad si das un
  `min_coverage` o 0, las series, tendencias, comparaciones, anomalías y la recuperación avisan con la cobertura del mejor paso,
  y dicen qué filtro de píxeles quita más de la región con menos cobertura, cuánta tendría datos sin él y cómo desactivarlo (p. ej.
  `--no-water`), o que los filtros no son la causa. Para eso cuentan otra vez los píxeles del mejor paso sin cada filtro, con una petición más a Earth Engine; si
  falla, o con más de 5 años, el aviso solo nombra los filtros activados. Quitar el filtro de nubes o el de nieve devuelve píxeles malos: es mejor
  un paso más largo u otra estación. Los estadísticos de un mapa (`region_stats`)
  sin zonas tienen la columna `coverage`, con un aviso por debajo de la mitad. La tabla de `compare_series` tiene la cobertura
  media de cada periodo (`coverage_reference`, `coverage_other`): si son distintas, parte de la diferencia puede venir de los
  píxeles que se ven. Los estadísticos por zonas y los mapas todavía no tienen este aviso.
- **Cuántas imágenes tiene un periodo** (`image_count` en Python y en el servidor MCP, `monitoreo count` en la línea
  de órdenes, `mo_image_count()` en R; el asistente lo pide por su cuenta): para cada año, mes o 16 días de un periodo,
  las **imágenes** del paso sobre la región (`n_images`), las **observaciones válidas por píxel** tras los filtros
  (`observations`: las imágenes con valor en cada píxel, de media en los píxeles con al menos una; `observations_all`: en
  todos los píxeles de la región, 0 en los que no tienen ninguna) y la **cobertura** (la fracción de la región con al
  menos una). Con pocos píxeles con datos la primera parece mucho: la LST de MODIS de Tabernas en el verano de 2020 tenía
  32 observaciones en el 10 % de sus píxeles con datos, y 3,4 de media en el municipio. Úsalo antes de una serie o una tendencia cuando los datos pueden ser
  pocos (los veranos de Landsat 5 en los años noventa, inviernos nubosos, una estación corta) para elegir el periodo,
  el paso y la estación. En QGIS y en la app de Earth Engine, la serie temporal con la métrica **count** da las
  observaciones. En los compuestos (16 días o un mes de MODIS: una imagen por paso, así que como mucho una observación
  por píxel) el gráfico dibuja en su lugar la cobertura, que sí distingue los pasos.
- Los valores de relleno de MODIS (p. ej. 250, nube, en la nieve de MOD10A1) se quitan siempre.
- Los datos que se dan por su ID ([Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id)) no tienen
  filtros por píxel: conservan solo su propia máscara.

En QGIS son las casillas **Remove pixels with** del grupo **Variable**; el filtro de lo que mide la variable se
desmarca y sale en gris al elegirla.

## Mareas

En las marismas, los llanos intermareales y los manglares, cada imagen ve el terreno más o menos cubierto de agua. Sentinel-2 y
Landsat pasan por un sitio casi a la misma hora, así que no ven todas las mareas: la marea lunar principal (M2, cada 12,42
horas) parece dar una vuelta cada **14,77 días**, la de las mareas vivas y muertas. Es el *aliasing* (solapamiento), como la rueda que en
una película parece girar despacio. La media de un año depende entonces de **qué mareas captaron sus pocas imágenes
despejadas**, y parte de los cambios entre años puede ser del agua y no de la vegetación
([Eleveld et al., 2014](https://doi.org/10.1016/j.rse.2013.12.019);
[Bishop-Taylor et al., 2019](https://doi.org/10.1016/j.ecss.2019.03.006)).

**El aviso.** Las series, comparaciones, anomalías, tendencias y la recuperación de Sentinel-2 y Landsat avisan cuando el 5 % de la
región o más es tierra que la marea puede cubrir: los píxeles de 30 m con una probabilidad del 50 % o más en el mapa de llanos
intermareales, marismas y manglares de 2019 de [Murray et al. (2022)](https://doi.org/10.1126/science.abm9583). Los dos límites
son de MonitorEO. El mapa no dice cuánto sube el mar: también marca tierra del Mediterráneo casi sin marea (el 20 % de una
región de la Camarga, el 24 % de una de Doñana, donde la marisma está detrás de un dique). Ahí, no hagas caso del aviso.

**La mediana y el percentil 90 no lo corrigen.** En siete humedales con marea de España, Portugal y Francia (WAVI de
Sentinel-2, de julio a septiembre, de 2017 a 2026), estimamos cada año con dos mitades separadas de sus imágenes: las dos
medianas diferían entre sí tanto como las dos medias o más, hasta 1,8 veces.

**Sin la marea** (`tide='m2'` en `time_series` y `trend_table`; `--tide m2`; **Sin la marea** en el plugin de QGIS y en la
aplicación de Earth Engine) quita ese ciclo de los valores anuales. No necesita datos de la marea:

1. Calcula el valor de cada imagen (cada día), no el del año, así que tarda más.
2. Se queda con las imágenes que ven al menos el 80 % de lo que la mejor ve de la región, y con los años que tienen 3 o más.
3. Ajusta a todas ellas un valor por año, una curva de la estación, y un seno y un coseno de 14,77 días.
4. Quita el seno y el coseno de cada imagen, y el valor del año es la media de sus imágenes.

**Solo lo hace si el ciclo es real.** El ajuste explicaría algo incluso con valores al azar, así que se juzga con imágenes que
no ha visto: cada imagen se predice con un ajuste hecho sin ella. La marea solo se quita si explica el 10 % o más de la
varianza de esas imágenes dentro de los años (`tide_r2_out`), con 30 imágenes o más, y si las de cada año se reparten por el
ciclo; si no, un año con solo mareas vivas no se podría distinguir de un año bueno. Cuando no se quita, los valores son las
medias de las imágenes, y un aviso dice por qué.

| Región (WAVI de Sentinel-2, de julio a septiembre, de 2017 a 2026) | Varianza explicada en imágenes que no se usaron | Error de un año, respecto al de sin corregir |
|---|---|---|
| Siete humedales con marea | del 44 al 92 % | del 29 al 80 % |
| Ocho sitios sin marea, del interior o detrás de un dique | 0,3 % o menos: no se aplica | (del 100 al 106 % si se aplicara) |

Con estos valores barajados al azar entre las fechas, se aplicó por error del 0 al 4 % de las veces. En Santoña, la tendencia del WAVI pasó de
+0,0031 al año (p = 0,38) a +0,0036 (p = 0,02); en la bahía del Mont-Saint-Michel, una tendencia cerca del límite (p = 0,08) se quedó
en cero. **Puede mostrar una tendencia o quitarla.**

**Cuidado**:

- Es para `step='annual'`, `metric='mean'` y las variables de Sentinel-2 y Landsat. No se puede combinar con el anillo de
  control, la cobertura mínima, los píxeles comunes ni los años a partir de sus meses. Sus tendencias no se comparan con las
  de la mediana, que tiene la marea.
- **Landsat es menos fiable que Sentinel-2.** Un satélite pasa cada 16 días, y entonces el ciclo parece una onda lenta de medio
  año, que un verano sin marea puede imitar. La opción le pide un ciclo más claro, el 30 % en vez del 10 % (en series
  simuladas sin marea, todavía lo pasó hasta un 5 %). Tampoco acepta los años en que la hora de Landsat cambió 15 minutos o más
  ([por qué](#lst-temperatura-de-la-superficie)), porque a otra hora se ve otra marea: usa los años desde 2013, o de 2005 a 2019.
- El ciclo es el mismo todos los años. Si la marisma cambia mucho (se pierde, o las plantas ocupan los llanos), queda parte de su marea.
- **Una subida del mar o del suelo sigue en los valores**: tampoco es la vegetación.
- Solo quita la marea M2. Las mareas meteorológicas, el caudal de los ríos y las demás mareas quedan como ruido.
- Donde el filtro de agua está activado por defecto (NDVI, EVI...), la opción quita el agua permanente en vez de la marcada en
  cada imagen: lo que marca cada imagen es la propia marea. En una marisma muy inundada y sin plantas la señal se puede perder.
- Estos valores son la media de las imágenes. Sin la opción, el valor es la media de los píxeles, cada uno con sus propias imágenes
  válidas: los dos pueden diferir un poco. El CSV tiene los dos valores de cada año, `value` y `value_images` (con la marea).
- Con pocas imágenes al año los valores siguen siendo inciertos. Comprueba el cambio con datos de campo, la serie diaria
  (`step='daily'`) o un mareógrafo.

Donde hay un mareógrafo o un modelo de la marea, otros métodos eligen o filtran las imágenes por su nivel de agua, como Eleveld et al. (2014) y
Bishop-Taylor et al. (2019); para las marismas de MODIS y Landsat están además los filtros de
[O'Connell et al. (2017)](https://doi.org/10.1016/j.rse.2017.08.008) y
[Narron et al. (2022)](https://doi.org/10.1016/j.ecolind.2022.109045). MonitorEO no los incluye.

## Corrección topográfica

En la montaña, la misma vegetación no se ve igual en todas las laderas. Una ladera orientada al sol recibe más luz y
se ve **más clara** en las imágenes; una orientada en sentido contrario se ve **más oscura**, como si tuviera menos
vegetación o una cubierta distinta. La **corrección topográfica** quita la mayor parte de ese efecto: lleva la
reflectancia de cada píxel a la que tendría si su ladera estuviera iluminada como un terreno llano, antes de calcular
la variable (NDVI, EVI...).

**Solo para Landsat.** Las imágenes de Sentinel-2 que usa MonitorEO (nivel 2A, procesadas con Sen2Cor) **ya vienen
corregidas** del relieve, y corregirlas otra vez las sobrecorregiría. En Sierra Nevada, en invierno, la reflectancia
mediana del infrarrojo cercano de las caras norte y sur (pendientes de más de 15°) es 0,068 y 0,262 en las imágenes de
Sentinel-2 sin corregir (nivel 1C), pero 0,191 y 0,184 en las de nivel 2A de MonitorEO. Landsat (Colección 2, nivel
2) no viene corregido: allí las caras norte son más oscuras (0,145 frente a 0,208 en el verano de 2021), y la
corrección las acerca (0,165 y 0,190).

### ¿Cuándo debo usarla?

Actívala (con Landsat) cuando:

- tu zona de estudio está **en montaña** (muchas pendientes de más de unos 5°), y
- **comparas laderas de distinta orientación** (umbrías frente a solanas, dos valles, las dos vertientes de una
  sierra), o haces un mapa de toda una sierra y no quieres que las umbrías parezcan más pobres de lo que son, o
- usas imágenes con el **sol bajo**: invierno, latitudes altas, primeras horas. Cuanto más bajo el sol, más sombras y
  más efecto del relieve.

Déjala desactivada cuando:

- el terreno es **llano o suavemente ondulado**: ahí no cambia nada (solo se corrigen las pendientes de 5° o más) y
  solo hace el cálculo más lento;
- solo sigues **el mismo sitio a lo largo de los años en la misma estación** (la tendencia del NDVI de un prado de
  verano): el sol y la pendiente son casi iguales cada año, así que el efecto del relieve apenas cambia la tendencia;
- la variable trata de **agua o nieve** (NDWI, NDSI): el agua es llana, y la nieve tiene sus propias reglas en la
  sombra (la SCF); o no es una reflectancia (LST, SCF, SCD, SMOD, CF, MODIS, el clima): esas no la admiten, y las
  herramientas lo dicen.

Si no lo tienes claro, calcula tu resultado con y sin ella: si los valores de las solanas y las umbrías se acercan,
merecía la pena.

### Cómo activarla

```python
quality={'topographic': True}                 # Python y el servidor MCP (con los demás filtros de píxel)
```

```r
quality = list(topographic = TRUE)            # R
```

```bash
monitoreo series NDVI --sensor Landsat --region '{"bbox": [-3.40, 37.03, -3.25, 37.10]}' --start 2021-06-01 --end 2021-09-30 --topographic-correction
```

En el plugin de QGIS es la casilla **Topographic correction (Landsat)** bajo **Remove pixels with**; en la app de
Earth Engine, la casilla **corrección topográfica SCS+C de Landsat** junto a los filtros de píxel. Solo se activan con
las variables de Landsat que son reflectancias. Al asistente de IA, pídesela con palabras («con la corrección
topográfica»).

### Cómo funciona

MonitorEO usa el método **SCS+C** (sol-cubierta-sensor + C) de [Soenen et al.
(2005)](https://doi.org/10.1109/TGRS.2005.852480), pensado para bosques en terreno abrupto. Para cada imagen:

1. Se calcula la **iluminación** de cada píxel, `IC = cos Z cos S + sen Z sen S cos(A − a)`, con la posición del sol
   en el momento de la imagen (cenit `Z` y acimut `A`) y la pendiente `S` y la orientación `a` del
   [SRTM](https://doi.org/10.1029/2005RG000183) (30 m). `IC` vale 1 en una ladera que mira de frente al sol, y 0 o
   menos en una que está en su propia sombra.
2. Para cada banda se ajusta una recta entre su reflectancia e `IC` en los píxeles de la **zona de estudio y 10 km
   a su alrededor** con pendiente de al menos 5°, iluminados por el sol y sin nubes: su ordenada `b` y su pendiente `m`
   dan `C = b / m`, que dice cuánta luz es difusa (no depende de la pendiente).
3. Cada banda se corrige como `L × (cos S cos Z + C) / (IC + C)`, y la variable se calcula con las bandas corregidas.
   El color verdadero de las mismas imágenes también se corrige.

Límites:

- Los píxeles con pendiente menor de 5°, en la sombra del relieve (`IC < 0`) o fuera del SRTM (al norte de 60° N y al
  sur de 56° S) conservan su reflectancia, igual que una banda cuya reflectancia no crece con la iluminación en la zona
  de estudio (`m ≤ 0`: no hay nada que corregir).
- `C` se ajusta en tu zona de estudio, así que el mismo píxel puede cambiar un poco entre dos resultados de zonas de
  estudio muy distintas.
- En laderas que el sol apenas ilumina (`IC` cerca de 0), la corrección puede dar valores demasiado altos en alguna
  imagen, como cualquier corrección SCS+C: mira con cuidado los mapas de las umbrías más empinadas, y mejor una mediana
  de varias imágenes (el mapa de un periodo) que una sola fecha.
- Necesita un ajuste por imagen: tarda más en Earth Engine. Una serie larga se pide en bloques de 5 años (12 meses, 23
  periodos de 16 días o 50 días), que pueden tardar varios minutos, porque más a la vez puede superar la capacidad de Earth
  Engine. En píxeles comunes (`common_pixels`) cada petición necesita toda la referencia, así que una larga aún puede superarla.

Los resultados lo dicen: el README y el informe tienen la línea **Topographic correction**, y citan a Soenen et al.
(2005) y el SRTM.

## Filtrar el área de estudio

Solo una parte del área de estudio: la vegetación por encima de 1.500 m, los píxeles donde llueve menos de 600 mm al
año, el terreno llano. Todas las herramientas con región admiten `where`, una lista de condiciones que los píxeles
deben cumplir todas; los demás quedan fuera de las series, mapas, estadísticas, tendencias, comparaciones, severidades
de incendios y descargas, como si estuvieran fuera de la región.

Cada condición es una variable del catálogo (con su sensor) entre `min` y `max` (uno de ellos, o los dos, en la unidad
de la variable), las clases de una capa categórica que dejar o quitar, o los usos del suelo que quitar según un mapa de
usos de un año ([Máscara de usos del suelo](#máscara-de-usos-del-suelo)):

```python
import monitoreo as mo
alto_y_seco = [
    {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500},
    {'variable': 'PRECIP', 'sensor': 'TerraClimate', 'metric': 'sum', 'temporal': 'annual', 'max': 600},
]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Modis', '2015-01-01', '2024-12-31', step='annual', where=alto_y_seco)
```

- Una **capa fija** (ELEVATION, SLOPE, ASPECT, TWI, BIO01 a BIO19) no tiene fechas: la condición es su valor.
- Un **ángulo** (`ASPECT`, grados desde el norte): un `min` mayor que el `max` cruza el norte, de `min` a 360 y de 0 a
  `max`: las laderas que miran al norte son `{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}`
  (*ASPECT (Copernicus) ≥ 315 or ≤ 45 °* en el README). Solo la orientación: en las demás variables, un `min` mayor que
  el `max` no deja ningún píxel.
- Una **capa categórica** (`ECOREGION`, `BIOME`) se filtra por sus clases, por sus códigos (`list_classes` los da), no
  por `min` ni `max`: `classes` deja solo los píxeles de esas clases y `exclude` los quita, p. ej. solo el bioma
  mediterráneo, `{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}`; una condición lleva una de las dos, no
  las dos. Un píxel se queda cuando las clases que se quedan cubren **la mitad o más de él** (o las que se quitan, menos
  de la mitad): en píxeles más del doble de grandes que los de la capa (1 km), la fracción de sus píxeles de 1 km, como
  en la [máscara de usos del suelo](#máscara-de-usos-del-suelo); si no, la clase del píxel. Donde la capa no tiene
  datos (el mar), el píxel queda fuera.
- Una **variable con fechas** se agrega en el periodo del resultado (su `start`, `end` y `season`) con la `metric` de
  la condición (por defecto `mean`; la CF y la SCF solo admiten la media, y los días de nieve la métrica `days`) y, si se quiere, `temporal` e `interannual`
  (la media de los totales anuales: `'metric': 'sum', 'temporal': 'annual'`) y `quality`. Con
  `'period': [inicio, fin]` usa su propio periodo, por ejemplo el clima de 1991-2020; una capa fija filtrada por una
  variable con fechas lo necesita.
- **Una sola máscara para todo el resultado**: los mismos píxeles en cada paso de una serie o una tendencia y en los
  dos periodos de una comparación (las condiciones del otro periodo se calculan en el periodo de referencia); en un
  incendio, en el periodo anterior.
- Un píxel donde una condición **no tiene datos** queda fuera (por ejemplo, un píxel siempre con nubes en el NDVI).
- Las condiciones se calculan en los píxeles del resultado: una de píxeles mayores (WorldClim, de 1 km, o la
  elevación, de 30 m, bajo los 10 m de Sentinel-2) se interpola en ellos (bilineal), como sus mapas, en todas las
  herramientas, también en la app de Earth Engine. Las de una capa categórica no se interpolan (la mitad del píxel,
  arriba).
- El README y el informe dicen qué píxeles se usaron (*Pixels of the region: only where ELEVATION (Copernicus) ≥
  1,500 m; ...*, *... BIOME (RESOLVE) is 12 Mediterranean Forests, Woodlands & Scrub*), y las referencias incluyen las
  de las variables de las condiciones.

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP | `where=[...]` en todas las funciones con región, p. ej. `[{'variable': 'BIOME', 'sensor': 'RESOLVE', 'classes': [12]}]`; en una receta de `download_variables`, para todas sus variables o para una |
| Línea de órdenes | `--where '[{"variable": "ELEVATION", "sensor": "Copernicus", "min": 1500}]'` en `series`, `image`, `trend` y `compare`; las clases, `'[{"variable": "BIOME", "sensor": "RESOLVE", "exclude": [13]}]'` |
| R | `where = list(list(variable = "ELEVATION", sensor = "Copernicus", min = 1500))`; las clases, `list(list(variable = "BIOME", sensor = "RESOLVE", classes = list(12)))` |
| Asistente | pídelo: *"NDVI por encima de 1.500 m en el Parque Nacional de Sierra Nevada"*, *"NDVI de Andalucía solo en el bioma mediterráneo"* |
| QGIS | **Only the pixels where**, en el grupo **Variable**: hasta dos condiciones; las que tienen fechas son la media en el **Period**; en una capa categórica, **is one of the classes** o **is none of the classes** y sus códigos (**Classes…** los busca) |
| App de Earth Engine | **Solo los píxeles donde**, bajo los filtros: una condición; con fechas, la media en el periodo; en una capa categórica, **es una de las clases** o **no es ninguna de las clases** y sus códigos (se buscan por su nombre) |

## Máscara de usos del suelo

Quita de un resultado los píxeles de algunos usos del suelo (masas de agua, pueblos, cultivos...), o deja solo los de
algunos (los bosques, el matorral...), según un mapa de usos del suelo de un año. Cada mapa tiene sus propias clases, así que la máscara usa nueve usos generales, los de Dynamic
World, y una tabla dice qué clases de cada mapa son cada uno. Es una condición de `where` (ver
[Filtrar el área de estudio](#filtrar-el-área-de-estudio)), así que la admiten todas las herramientas con región,
también junto a condiciones sobre variables:

```python
import monitoreo as mo
sin_agua_ni_pueblos = [{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual',
               where=sin_agua_ni_pueblos)
solo_arboles = [{'landcover': 'CORINE', 'year': 2018, 'classes': ['trees']}]
mo.time_series({'wdpa_id': 389011}, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31', step='annual', where=solo_arboles)
```

| `landcover` | Mapa | Píxel | Cobertura | Años | Qué mapa del año |
|---|---|---|---|---|---|
| `WorldCover` | ESA WorldCover | 10 m | el mundo | 2020 (v100), 2021 (v200) | el mapa del año |
| `DynamicWorld` | Dynamic World | 10 m | el mundo | cada año desde 2016 | la clase más frecuente de las imágenes del año en la región |
| `CORINE` | CORINE Land Cover | 100 m | Europa | 1990, 2000, 2006, 2012, 2018 | el mapa del año (sus 44 clases) |
| `MODIS` | MODIS MCD12Q1 | 500 m | el mundo | cada año de 2001 a 2025 | el mapa del año (clases IGBP) |

- `year` es un año del mapa (por defecto el último; en Dynamic World, el último año completo). Elige el más cercano al
  periodo del resultado: un mapa es la foto de un año, y los usos cambian (un embalse nuevo, un barrio nuevo, un
  incendio). **Para estudiar un incendio, una tala u otra perturbación, usa un mapa de un año anterior a ella**: en uno
  posterior, el bosque quemado puede ser suelo desnudo (la clase 334 de CORINE) o matorral, y `'classes': ['trees']`
  quitaría justo los píxeles que estudias.
- **Cuidado con las superficies oscuras sin vegetación** (p. ej. la lava reciente): los mapas pueden tomarlas por agua, árboles o
  zonas construidas (ver [Cambios de un mapa de usos del suelo](#cambios-de-un-mapa-de-usos-del-suelo)). Comprueba el mapa
  con el NDVI o el [color verdadero](#color-verdadero-rgb-de-las-imágenes) antes de usarlo como máscara.
- `exclude` (los usos que quitar) o `classes` (los únicos que conservar), uno de los dos: una lista de `water`, `trees`,
  `grassland`, `wetland`, `cropland`, `shrubland`, `built`, `bare` y `snow`.
- Con `exclude`, un píxel del resultado queda fuera cuando los usos excluidos, sumados, cubren **la mitad o más de él**;
  con `classes`, se conserva cuando los usos elegidos, sumados, cubren **la mitad o más de él**. En píxeles más del doble
  de grandes que los del mapa (MODIS a 250 m con un mapa de 10 m), cuenta la fracción de sus píxeles del mapa; si no, la
  clase del mapa en el píxel. En un píxel que el mapa solo cubre en parte (el borde de CORINE), la fracción es la de su
  parte con datos. Por ejemplo, un píxel de 1 km con un 45 % de árboles, un 30 % de matorral y un 25 % de
  cultivo no está en `'classes': ['trees']`, pero sí en `'classes': ['trees', 'shrubland']`.
- `trees` es más amplio que «bosque»: incluye el matorral boscoso de transición de CORINE (324) y las sabanas arboladas de
  MODIS, y no las dehesas (244), que son cultivos (ver [la tabla](#la-tabla-de-correspondencias)). Puede ser una parte
  grande: en el Parque Natural de la Sierra de Baza, 11.344 de las 32.878 ha de árboles de CORINE 2000 (el 35 %) son de la clase 324.
- **Las clases del mapa, por su código**: `classes` y `exclude` también admiten los códigos de las clases del mapa, solos o
  junto a usos generales: `'classes': [312]` es solo el bosque de coníferas de CORINE, `'classes': [311, 312, 313]` los
  bosques sin el 324, y `'exclude': ['water', 324]` quita el agua y el 324. Un código es de su mapa: el 10 es la cubierta
  arbórea de WorldCover y los pastizales de MODIS. El README de cada resultado dice qué clases se conservaron o se quitaron
  (*Classes of the land cover map: kept, of CORINE Land Cover 2000: 312 Coniferous forest*). Una clase más fina no es más segura: los mapas
  confunden más las clases parecidas que los usos generales, y CORINE no tiene manchas de menos de 25 ha.
- Con `classes`, los píxeles que mezclan muchos usos, sin ninguno en la mitad, no están en ninguno: los resultados de cada
  uso por separado no suman la región entera. Y un píxel conservado puede tener hasta la mitad de otros usos, así que su
  valor no es de árboles puros. Para comparar usos en una sola tabla están las
  [zonas](#gradientes-franjas-de-altitud-y-perfiles), que usan otra regla: el uso más frecuente de cada píxel.
- Donde el mapa **no tiene datos**, los píxeles quedan fuera, como con las demás condiciones: CORINE fuera de Europa no
  deja nada.
- **Una sola máscara para todo el resultado**: los mismos píxeles en cada paso de una serie o una tendencia, en los dos
  periodos de una comparación y antes y después de un incendio.
- El README y el informe lo dicen (*Pixels of the region: only where the land cover is not water or built-up
  (CORINE Land Cover 2018)*, o *is trees*), los títulos también (*without water or built-up, CORINE 2018*; *only trees,
  CORINE 2018*), y las referencias y créditos incluyen los del mapa de ese año y de su tabla.

### La tabla de correspondencias

| Uso del suelo | `exclude`, `classes` | ESA WorldCover | Dynamic World | CORINE Land Cover | MODIS MCD12Q1 |
|---|---|---|---|---|---|
| Agua | `water` | 80 Permanent water bodies | 0 water | 511, 512, 521, 522, 523 | 17 Water Bodies |
| Árboles | `trees` | 10 Tree cover | 1 trees | 311, 312, 313, 324 | 1 Evergreen Needleleaf Forests, 2 Evergreen Broadleaf Forests, 3 Deciduous Needleleaf Forests, 4 Deciduous Broadleaf Forests, 5 Mixed Forests, 8 Woody Savannas |
| Pastizal | `grassland` | 30 Grassland | 2 grass | 231, 321 | 9 Savannas, 10 Grasslands |
| Humedales | `wetland` | 90 Herbaceous wetland, 95 Mangroves | 3 flooded_vegetation | 411, 412, 421, 422, 423 | 11 Permanent Wetlands |
| Cultivos | `cropland` | 40 Cropland | 4 crops | 211, 212, 213, 221, 222, 223, 241, 242, 243, 244 | 12 Croplands, 14 Cropland/Natural Vegetation Mosaics |
| Matorral | `shrubland` | 20 Shrubland | 5 shrub_and_scrub | 322, 323 | 6 Closed Shrublands, 7 Open Shrublands |
| Urbano y artificial | `built` | 50 Built-up | 6 built | 111, 112, 121, 122, 123, 124, 131, 132, 133, 141, 142 | 13 Urban and Built-up Lands |
| Suelo desnudo | `bare` | 60 Bare / sparse vegetation, 100 Moss and lichen | 7 bare | 331, 332, 333, 334 | 16 Barren |
| Nieve y hielo | `snow` | 70 Snow and ice | 8 snow_and_ice | 335 | 15 Permanent Snow and Ice |

CORINE Land Cover va por sus códigos: `monitoreo landcover --map CORINE` (o `landcover_maps`, `mo_landcover_maps()`, el ⓘ
de **Land covers** en QGIS) da sus nombres. Cómo pasan las clases de cada mapa a los usos generales:

- **ESA WorldCover**: como [Venter et al. (2022)](https://doi.org/10.3390/rs14164101), que lo armonizaron con Dynamic
  World: suelo desnudo / vegetación escasa y musgos y líquenes son suelo desnudo; humedal herbáceo y manglares,
  humedales.
- **Dynamic World**: sus propias clases son los usos generales ([Brown et al., 2022](https://doi.org/10.1038/s41597-022-01307-4)).
- **CORINE Land Cover**: según la
  [correspondencia de las clases de CORINE y los tipos de ecosistema de MAES](https://biodiversity.europa.eu/maes/correspondence-between-corine-land-cover-classes-and-ecosystem-types)
  (BISE, 2023): todas las superficies artificiales (1xx, también las zonas verdes urbanas y las instalaciones
  deportivas y recreativas) son urbano y artificial; las zonas agrícolas son cultivos, también los sistemas
  agroforestales (244, las dehesas), pero los prados (231) son pastizal; los bosques y el matorral boscoso de
  transición (324), árboles; landas, brezales y vegetación esclerófila, matorral; playas, roquedos, zonas con poca
  vegetación y zonas quemadas, suelo desnudo; los glaciares (335), nieve y hielo; los humedales continentales y
  marítimos (también las salinas y las zonas intermareales, como los clasifica CORINE), humedales; ríos, lagos,
  lagunas costeras, estuarios y el mar, agua.
- **MODIS MCD12Q1**: según las definiciones de las clases IGBP: los bosques y las sabanas arboladas (más del 30 % de
  cubierta arbórea) son árboles; las sabanas (10 a 30 % de árboles) y los pastizales, pastizal; los mosaicos de cultivo
  y vegetación natural, cultivos.

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP | `where=[{'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}]` o, para conservar solo algunos, `'classes': ['trees']`, o `'classes': [312]`, una clase del mapa; `landcover_maps()` lista los mapas, sus años y las clases de cada mapa en cada uso |
| Línea de órdenes | `--where '[{"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}]'` o `"classes": ["trees"]`, o `"classes": [312]`; `monitoreo landcover` (y `monitoreo landcover --map CORINE`) los lista |
| R | `where = list(list(landcover = "CORINE", year = 2018, exclude = c("water", "built")))` o `classes = "trees"`, o `classes = 312`; `mo_landcover_maps()` los lista |
| Asistente | pídelo: *"NDVI de 2023 en la provincia de Granada sin las masas de agua ni los pueblos"*, *"solo los bosques"* |
| QGIS | el grupo **Land cover mask**, antes de **Variable**: márcalo y elige el mapa (**Map**), su año (**Year**), si quitar los usos (**Leave out these land covers**) o quedarse solo con ellos (**Keep only these land covers**), y cuáles (**Land covers**), cada uno con las clases del mapa en él, para marcarlo entero o clase por clase |
| App de Earth Engine | **Máscara de usos del suelo**, antes del tema: **Quitar algunos usos del suelo o quedarse solo con ellos**, y luego el mapa, su año, qué hacer con los usos y cuáles, enteros o clase por clase (**Ver las clases del mapa en cada uso**) |

Referencias de los mapas: Zanaga et al. (2021), [ESA WorldCover 10 m 2020 v100](https://doi.org/10.5281/zenodo.5571936);
Zanaga et al. (2022), [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221); Brown et al. (2022),
[Dynamic World](https://doi.org/10.1038/s41597-022-01307-4); European Environment Agency (2019), CORINE Land Cover
[1990](https://doi.org/10.2909/c89324ef-7729-4477-9f1b-623f5f88eaa1),
[2000](https://doi.org/10.2909/ddacbd5e-068f-4e52-a596-d606e8de7f40),
[2006](https://doi.org/10.2909/08560441-2fd5-4eb9-bf4c-9ef16725726a),
[2012](https://doi.org/10.2909/a84ae124-c5c5-4577-8e10-511bfe55cc0d) y
[2018](https://doi.org/10.2909/960998c1-1870-4e82-8051-6485205ebbac) (ráster de 100 m), cuyos resultados dicen
*Generated using European Union's Copernicus Land Monitoring Service information*; Friedl y Sulla-Menashe (2022),
[MCD12Q1 v061](https://doi.org/10.5067/MODIS/MCD12Q1.061).

## Superficie por clase

Las **hectáreas** y el **%** de cada clase sobre cada polígono de una región, como las estadísticas zonales por grupo de
geemap (Wu, 2020), de uno de:

- **Un mapa de usos del suelo** de un año (los de la [máscara de usos del suelo](#máscara-de-usos-del-suelo): ESA
  WorldCover, Dynamic World, CORINE Land Cover, MODIS MCD12Q1): cada clase del mapa, con su uso del suelo general, y
  las hectáreas de cada uso del suelo general.
- **El mapa de una variable cortado en unos valores** (*cortes*), también de una capa fija: p. ej. `1500, 2000, 2500`
  para la elevación da las franjas de menos de 1500 m, de 1500 a 2000 m, de 2000 a 2500 m y de 2500 m o más; un valor
  igual a un corte va a la clase de arriba. Con comas decimales, sepáralos con punto y coma: `0,1; 0,2`.
- **La tendencia de una variable en cada píxel** ([Mann-Kendall y Sen](#tendencias-estacionales-mann-kendall-y-sen)):
  disminución significativa (p-valor por debajo de 0,05 y pendiente negativa), sin tendencia significativa, y aumento
  significativo, con las [hectáreas esperadas por azar](#hectáreas-esperadas-por-azar-en-la-tendencia).
- **Las clases de una capa categórica** ([ECOREGION y BIOME](#ecoregion-y-biome-ecorregiones-y-biomas)), con la
  variable y el sensor, sin cortes ni tendencia: sus propias clases con superficie en algún polígono de la región, cada
  una con su color; las ecorregiones, con su bioma (`group` y `group_label`), y las hectáreas de cada bioma
  (`by_group`). Se suman en los píxeles de la capa (1 km, rasterizada a su píxel nominal), sin la clase mayoritaria de
  píxeles mayores, que favorecería a las clases grandes.

La superficie de cada píxel es su superficie real sobre el terreno, sumada en los píxeles de los datos (mayores en
regiones grandes, para que la mayor tenga unos 10 millones de píxeles). Los píxeles sin datos (sin clase o, para las
clases de una variable, quitados por los filtros de píxeles, la máscara de usos del suelo o *Solo los píxeles donde*)
no cuentan: **el % es de la superficie con una clase**. En los cortes y la tendencia, la columna
`coverage` da **qué parte de la región tiene datos** (de 0 a 1); si es menos del 90 %, un aviso lo dice, porque las
hectáreas son solo las de esa parte: no las compares con las de otro año sin mirarla. Una región sin ningún dato no tiene
hectáreas, no 0. Un mapa de usos del suelo tiene sus propias clases: las
herramientas rechazan con él la máscara de usos del suelo y *Solo los píxeles donde* (son para las clases de una
variable, cortes y tendencia, y para las de una capa categórica). Cada polígono de la región tiene sus filas, también los polígonos con el mismo nombre
(p. ej. las áreas de la WDPA de un nombre), como en las estadísticas de una región. El resultado tiene un gráfico de
barras (cada clase con su color: los de Dynamic World para los usos del suelo, los de la escala de colores para las
clases de una variable, rojo y verde para la tendencia (azul y rojo para la de una temperatura), los de RESOLVE para las ecorregiones y los biomas), la tabla y
su CSV con el README.

### Hectáreas esperadas por azar en la tendencia

Una prueba con p < 0,05 encuentra una «tendencia» en cerca del 5 % de los píxeles que no tienen ninguna. Por eso la superficie por
clase de una tendencia dice en una línea cuántas hectáreas daría **solo el azar**: el 5 % de las hectáreas analizadas (`alpha` ×
`tested_ha`), **la mitad como descensos y la mitad como aumentos**, porque la prueba mira en los dos sentidos y, sin tendencia, ninguno es más probable. La
columna `by_chance_ha` da esa mitad en cada región, al lado de las hectáreas de cada clase significativa.

Ejemplo: el LSWI de Landsat en el bosque de frondosas (CORINE 311) del Parque Nacional de Cabañeros, veranos de 1985 a 2026. De 14 607 ha analizadas,
4408 bajan y 2971 suben con p < 0,05. Sin ninguna tendencia se esperarían unas 730 ha: 365 en cada sentido, y no 730 entre los descensos.

**Es una media, no un límite, y compararse con ella no es una prueba:**

- **Los píxeles de una región comparten el tiempo que hace.** Un final seco del periodo los baja a todos a la vez. La media es la misma, pero
  el azar da poco en la mayoría de las regiones y mucho en unas pocas.
- **Cada año depende del anterior.** Esto sí sube la media: la prueba encuentra más tendencias falsas de las que dice, y
  [MK-AR1](#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw) corrige la mayor parte, no todo.
- **Con pocos años, la prueba da menos.** El valor p de Mann-Kendall es aproximado, y con años independientes la parte que tiene de verdad
  p < 0,05 es el 0 % con 4 años, el 1,7 % con 5 o 6, el 3 % con 7 u 8 y del 4,5 al 5 % desde 9. La línea y la columna usan esa parte
  exacta cuando es claramente menor que `alpha` (con `mk` y `mk-ar1`).

Regiones simuladas, 42 años (250 regiones de 400 píxeles en cada caso; simulación propia, no publicada; φ: cuánto depende cada año del
anterior). El primer número es de Mann-Kendall y el segundo de MK-AR1:

| Región | Sin tendencia: superficie media con p < 0,05 | Sin tendencia: una región de cada 20 da más de | Sin tendencia: regiones con algún píxel significativo, FDR q = 0,1 | Un quinto de los píxeles con tendencia: parte falsa de la superficie significativa, FDR q = 0,1 (media) |
| --- | --- | --- | --- | --- |
| Cada píxel por su cuenta | 5 / 4 % | 7 / 5 % | 7 / 5 % | 7 / 5 % |
| La mitad de la varianza es tiempo común | 4 / 3 % | 20 / 17 % | 4 / 3 % | 6 / 4 % |
| Lo mismo, y φ = 0,3 | 14 / 6 % | 46 / 23 % | 38 / 14 % | 25 / 11 % |
| Lo mismo, y φ = 0,6 | 32 / 8 % | 70 / 26 % | 97 / 40 % | 47 / 13 % |

**Con una tasa de falsos descubrimientos** (`fdr`, p. ej. 0,1, en vez de `alpha`), las clases son las significativas con esa tasa sobre
todos los píxeles de la región, con el mismo umbral p\* que el [mapa de la tendencia](#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia). La línea
dice cuántas hectáreas son q × las significativas. Léela bien:

- **q limita una media de muchas regiones parecidas, no las hectáreas falsas de la tuya.** En la simulación con tiempo común y un quinto de los
  píxeles con tendencia, la parte falsa media fue del 6 %, pero una región de cada seis pasó del 10 %, y una de cada 20, del 27 %. Y en una
  región sin ninguna tendencia, todo lo significativo es falso.
- **Cuenta juntos los descensos y los aumentos**, y juntas todas las entidades de la región. Si un sentido tiene pocas hectáreas, todas pueden ser
  falsas, y la línea lo dice.
- **Vale cuando los píxeles comparten el tiempo que hace, pero no cuando cada año depende del anterior.** La prueba `mk-ar1` la acerca a q si φ es de
  cerca de 0,3, y se queda corta con 0,6 (la tabla).
- **No siempre da menos hectáreas.** Donde la mitad de la superficie tiene tendencia, p\* es de cerca de 0,05, y en Cabañeros las dos dan lo
  mismo (con `mk-ar1` y q = 0,1, bajan 3859 ha y suben 2729).
- El umbral es el de los píxeles de los datos. En regiones muy grandes (más de unas 900 000 ha con Landsat), o con una `scale` más gruesa, las
  hectáreas se miden con píxeles más grandes, y q es solo aproximada.

Qué hacer: da el FDR si el resultado es «cuántas hectáreas cambian»; usa `mk-ar1`; y, para decir que cambia *el bosque en conjunto*, prueba su media en
la [tabla de tendencias](#tendencias-estacionales-mann-kendall-y-sen), una sola prueba, en vez de contar píxeles.

En cada herramienta: `--fdr` en la línea de comandos, `fdr` en Python, R y el servidor MCP, y la tasa de falsos descubrimientos de
**Trends** en el plugin de QGIS y en la app de Earth Engine (ahí también en **Area by class**).

### Superficie por clase en el tiempo

Con **cortes** y un **paso** (cada año, mes o 16 días), las hectáreas de cada clase en **cada paso** en vez de las de todo el
periodo: una fila por región, paso y clase, un gráfico en el tiempo (un panel por clase, con su propio eje desde 0) y las
**cifras clave** de cada clase: su primer paso, el menor, el mayor y el último, con sus fechas y los cambios entre ellos, siempre en
hectáreas y en %: «-50,0 ha (-50,0 %)». **Lee los dos juntos**: desde unas pocas hectáreas el % puede ser enorme y decir poco (de
16,1 a 9324,8 ha, «+9308,7 ha (+57.818,0 %)»), y unos pocos píxeles mal clasificados pueden dar un % grande sin un cambio real.
Desde 0 ha no hay %, solo las hectáreas (`percent` está vacío en la respuesta). Cada
paso es la métrica temporal de sus propias imágenes (por defecto, la mediana) cortada en esos valores, solo de los días de la
**temporada**, si se da; la agregación temporal y la métrica entre años son las de un solo mapa, así que no van con un paso. En
la tendencia, el paso es el de la tendencia; un mapa de usos del suelo o una capa categórica no tienen pasos, y las
herramientas lo dicen.

Por años, y con 10 o más con datos suficientes, las cifras clave tienen también la **tendencia** de las hectáreas de cada clase: la
pendiente de Sen, en hectáreas por año, y el valor p de Mann-Kendall al 0,05. Para saber si la superficie cambia, mira la tendencia y no el
cambio del primer año al último, que depende de si esos dos años fueron secos o húmedos. Tres cosas que tener en cuenta:

- Dice cuándo no se sostiene **si cada año depende del anterior** (MK-AR1, `p_ar1`; ver [Tendencias](#tendencias-estacionales-mann-kendall-y-sen)).
- Es ***no segura*** (`unsure`) si el % de la superficie con datos da otra conclusión: entonces las hectáreas pueden seguir a los píxeles
  sin datos de cada año (`no_data_ha`), no a la clase.
- Lo que gana una clase lo pierden otras, así que las tendencias de las clases de una región no son pruebas independientes. Y una tendencia
  no significativa no demuestra que nada cambie.
- Con **0 ha en la mayoría de los años**, la pendiente de Sen es 0 aunque los últimos suban: la línea dice la dirección. Ahí la prueba es
  conservadora (su varianza no corrige los valores iguales) y puede no ver un cambio: mira el gráfico.

Qué mirar antes de comparar dos pasos:

- **Hectáreas sin datos** (`no_data_ha`): las nubes, sombras y bandas quitadas en ese paso. Pueden ser de cualquier clase. Un
  cambio al que podrían dar la vuelta, si todas fueran de esa clase, se marca como *no seguro*. También cuentan los
  píxeles que nunca tienen datos (el mar, en una variable de tierra), porque la tabla no los distingue de las nubes: dibuja la
  región sin ellos o todos los cambios podrán salir como *no seguros*.
- **Cobertura baja** (`low_coverage`: 1): el paso ve menos del 80 % de lo que ve el mejor paso de la región, y sus hectáreas son
  demasiado bajas, o tiene datos en pocos de sus días, y pueden ser las de otra época del año; se dibuja hueco y queda fuera de las cifras clave.
- **Pasos incompletos** (`partial`: 1): el periodo corta el año o el mes, o aún no ha terminado; también quedan fuera.
- Un paso sin ningún dato no tiene hectáreas, no 0. Una línea bajo la tabla dice por qué: no hay imágenes en él, o ninguno de
  sus píxeles es válido (nubes, filtros de píxeles o máscara); con varias regiones, lo dice de cada una. Con Landsat dice también si Landsat 7 puede rellenarlo: p. ej. el verano de 2012, entre
  Landsat 5 y Landsat 8 (`--landsat7-fill`, o `{'landsat7': 'fill'}`).

Los colores de las clases son los del mapa de la variable en el centro de cada clase; la primera y la última, que son
abiertas, llegan hasta los extremos del rango de la variable (si dos se vieran iguales, se separan un poco). Así, un NDVI menor de
0,3 es naranja, y el azul es solo el de las clases por debajo de 0 ([Colores de los mapas](#colores-de-los-mapas)). El NDWI de agua libre de Sentinel-2 y Landsat tiene colores con significado: azul desde 0, el agua, y un tono neutro
por debajo.

#### Ejemplo: la superficie de agua de un embalse, año a año

Las hectáreas de agua del embalse de La Viñuela (Málaga) cada septiembre, cerca del mínimo del año: el
[NDWI](#ndwi-índice-de-agua-de-diferencia-normalizada) de agua libre de Sentinel-2 (McFeeters, 1996), corte `0`, paso *cada
año*, temporada del 09-01 al 09-30.

1. **La región**: un rectángulo alrededor del embalse, mayor que él cuando está lleno y casi sin otra agua dentro. Es el del
   ejemplo del [NDWI](#ndwi-índice-de-agua-de-diferencia-normalizada), con la misma métrica, así que los dos dan las mismas
   hectáreas.
2. **La temporada**: las mismas semanas cada año, para no mezclar meses húmedos y secos; un mes tiene varias imágenes, y
   su media depende menos que una sola de las nubes y los reflejos del sol que queden. Con la mediana (la de por defecto), a la
   que una imagen mala cambia menos, estas hectáreas difieren en 2 como mucho.
3. **El corte**: 0 es el umbral de McFeeters (1996). Es una convención: el mejor cambia con la imagen y con lo que se mezcla en
   los píxeles de la orilla (Ji et al., 2009).
4. **Compruébalo con 0,1 y -0,1**: si la conclusión cambia con ellos, no es un resultado.

```python
import monitoreo.services as mo
caja = {'bbox': [-4.23, 36.84, -4.14, 36.93]}
for corte in (0, 0.1, -0.1):
    w = mo.area_by_class(caja, 'NDWI', 'Sentinel-2', '2018-01-01', '2026-12-31', metric='mean',
                         season=['09-01', '09-30'], breaks=[corte], step='annual',
                         csv=f'agua_{corte}.csv', chart=f'agua_{corte}.png')
    print(w['summary'][1])   # la clase por encima del corte
```

Hectáreas por encima de cada corte (calculadas el 31 de diciembre de 2026; cobertura 1 y de 6 a 9 imágenes cada septiembre):

| Septiembre | 0,1 | **0** | -0,1 |
|---|---|---|---|
| 2018 | 305,1 | 311,7 | 334,9 |
| 2019 | 287,7 | 294,2 | 319,1 |
| 2020 | 266,3 | 272,2 | 288,1 |
| 2021 | 223,5 | 230,0 | 256,5 |
| 2022 | 146,1 | 150,4 | 165,9 |
| 2023 | 123,8 | 127,7 | 150,1 |
| 2024 | 175,9 | 180,4 | 201,1 |
| 2025 | 332,5 | 337,8 | 356,6 |
| 2026 | 525,5 | 532,6 | 552,7 |

- **Lo que se mantiene**: con los tres cortes, el año menor es 2023 y el mayor 2026, y la bajada de 2018 a 2023 es del -59,4 %,
  -59,0 % y -55,2 %.
- **Lo que no**: las hectáreas en sí. Con -0,1 son entre un 4 y un 18 % más que con 0, sobre todo en 2023, cuando la orilla de
  agua somera y barro húmedo es una parte mayor del embalse. Da el intervalo, no solo un número.
- **Es una superficie, no un volumen**: las hectáreas y el agua embalsada no son proporcionales (depende de la forma del
  vaso). Tampoco es una tendencia: son nueve valores que bajan y vuelven a subir; para eso, ver
  [Mann-Kendall y Sen](#tendencias-estacionales-mann-kendall-y-sen).
- **Los pasos más cortos tienen más ruido**: en pasos de 16 días, el del 18 de febrero de 2019 dejó casi todo el embalse por
  debajo de 0,1, con pocas imágenes. No leas el cambio de un solo paso corto como un cambio del embalse.
- Estas hectáreas no se han comprobado con datos de campo ni con los niveles de la presa. Para validarlas, compáralas con la
  superficie o el volumen oficial de las mismas fechas, o con una ortofoto.

Ji, L., Zhang, L., & Wylie, B. (2009). Analysis of dynamic thresholds for the Normalized Difference Water Index.
*Photogrammetric Engineering & Remote Sensing*, 75(11), 1307-1317. https://doi.org/10.14358/PERS.75.11.1307

McFeeters, S. K. (1996). The use of the Normalized Difference Water Index (NDWI) in the delineation of open water features.
*International Journal of Remote Sensing*, 17(7), 1425-1432. https://doi.org/10.1080/01431169608948714

### Cambios de un mapa de usos del suelo

Con **dos años** de un mapa de usos del suelo (p. ej. CORINE Land Cover 2006 y 2018), la superficie de **cada par de
clases**: la clase de cada píxel en el primer año y en el otro (la misma clase: sin cambio). El resultado tiene las
hectáreas y el % de cada par de clases y de cada par de usos del suelo generales, la superficie que **cambió** y la que
**no cambió** en cada región (por clase del mapa: un cambio entre dos clases del mismo uso general también es un cambio)
y un **diagrama de Sankey** de los usos del suelo generales, el primer año a la izquierda y el otro a la derecha, cada
banda tan ancha como sus hectáreas, como los diagramas de cambios de usos del suelo de geemap (el del primer polígono
de la región, con su nombre en el título, si tiene varios). El [visor de resultados](Visor-de-resultados) y la app de
Earth Engine dibujan en su lugar un gráfico de cada región: una barra por cada uso general del primer año, dividida
según el uso que tiene en el otro año, cada uno en su color. Compara años del mismo
mapa: cada mapa tiene sus clases y sus errores, y algunos cambios entre años son cambios en cómo se hizo el mapa, no del
terreno.

**La diferencia entre dos mapas de CORINE no es una tasa de cambio.** Mezcla los cambios del terreno con los cambios de método y las
correcciones de los mapas, así que todas las herramientas dan un aviso con ella, que nombra los dos mapas seguidos que más
difieren, y el resultado tiene la superficie distinta entre **cada dos mapas seguidos** del periodo (`by_pair`, solo con CORINE; el
visor de resultados tiene solo el aviso): si casi toda está en un par, lo primero que hay que sospechar es del método, aunque un gran incendio
también puede hacerlo. Un
píxel puede cambiar más de una vez o volver a su clase, así que los pares no suman el cambio entre el primer año y el último.
Superficie distinta entre mapas seguidos en algunos parques (llamadas a `area_by_class`, enero de 2027):

| Parque | 1990-2000 | 2000-2006 | 2006-2012 | 2012-2018 |
|---|---|---|---|---|
| Somiedo (España) | 0,6 % | **45 %** | 2,5 % | 0 % |
| Ordesa y Monte Perdido (España) | 0 % | **32 %** | 2,4 % | 0 % |
| Picos de Europa (España) | 0,3 % | **43 %** | 2,9 % | 0 % |
| Peneda-Gerês (Portugal) | 24 % | **40 %** | 34 % | 1,5 % |
| Vanoise (Francia) | 4,3 % | **9,5 %** | 0,2 % | 0 % |

- En **España** hay una ruptura entre 2000 y 2006. Allí CORINE se hizo por fotointerpretación hasta el primer mapa de 2006; después,
  el mapa de 2006 se rehízo generalizando el SIOSE, la base de datos nacional de ocupación del suelo, de más detalle, y el de 2000 no
  (Martínez-Fernández et al. 2019). Los mapas de Earth Engine (versión 20) parecen llevar el rehecho: la ruptura está entre 2000 y 2006.
  En los mapas que distribuye el Instituto Geográfico Nacional, con el primer mapa de 2006, la misma ruptura está **entre 2006 y
  2012**: en Asturias, el 36,5 % de la superficie es distinta entre esos dos mapas, y según CLC-Change solo cambió el 1,3 %
  (García-Álvarez y Camacho Olmedo 2022, un preprint; los mismos
  autores publicaron el artículo revisado en 2023).
- Eso no quiere decir que no cambiara nada en el terreno: una parte es real (incendios, repoblaciones, pastos abandonados), pero estos
  mapas solos no dicen cuánta.
- Para los cambios, Copernicus recomienda [CLC-Change](https://land.copernicus.eu/en/faq/products/corine-land-cover/should-i-use-corine-land-cover-status-or-change-products-to-analyze-the-differences-between-2000-and-2018),
  las capas con los cambios de 5 ha o más cartografiados uno a uno, y no la diferencia entre dos mapas. MonitorEO no las tiene: no
  están en el catálogo de Earth Engine (comprobado en enero de 2027).
- Para comprobar un cambio, mira la tendencia del NDVI u otro índice en la misma zona, u ortofotos de las dos fechas.

Martínez-Fernández, J., Ruiz-Benito, P., Bonet, A., & Gómez, C. (2019). Methodological variations in the production of CORINE land
cover and consequences for long-term land cover change studies. The case of Spain. *International Journal of Remote Sensing*,
40(23), 8914-8932. https://doi.org/10.1080/01431161.2019.1624864

García-Álvarez, D., & Camacho Olmedo, M. T. (2023). Analysing the inconsistencies of CORINE status layers (CLC) and layers of changes
(CHA) (1990-2018) for a Spanish case study. *Annals of GIS*, 29(3), 369-386. https://doi.org/10.1080/19475683.2023.2166583

García-Álvarez, D., & Camacho Olmedo, M. T. (2022). Analyzing the uncertainty of the CORINE Land Cover time series (1990-2018) for
Spain. *EarthArXiv* (preprint). https://doi.org/10.31223/x5qd1f

**Comprueba los cambios de las superficies oscuras sin vegetación** con el NDVI o el
[color verdadero](#color-verdadero-rgb-de-las-imágenes) de las mismas fechas: la lava refleja poca luz en todas las bandas,
como el agua. En la colada de 2021 de La Palma (dentro de un contorno aproximado, dibujado a mano), 568 ha pasaron de un NDVI
de Sentinel-2 de 0,1 o más en 2020 a menos de 0,1 en 2025; Dynamic World 2025 llama a la mitad suelo desnudo (281 ha), y al
resto agua (161 ha, el 28 %), árboles (86 ha, el 15 %) o zonas construidas (35 ha, el 6 %), entre otras clases. Es un solo caso: no da la tasa de
error del mapa en otros lugares.

## Gradientes: franjas de altitud y perfiles

Cómo cambia una variable con la altitud (la nieve, el verdor o la temperatura del valle a las cumbres), como las
estadísticas zonales por grupo y los transectos de geemap (Wu, 2020):

- **Estadísticas de cada franja**: los estadísticos del mapa de una variable (por defecto, los de las estadísticas de
  una región y los percentiles 25 y 75) en cada **franja** de otra variable cortada en unos valores: la elevación
  (`1500, 2000, 2500`: menos de 1500 m, de 1500 a 2000 m, ...), la pendiente, el TWI o una variable bioclimática de
  WorldClim;
  una variable con fechas se agrega en el periodo del resultado, o en el suyo (`"period": [inicio, fin]`). Cada franja
  de cada polígono de la región tiene su fila, con sus píxeles y sus límites (`zone_from`, `zone_to`, en la unidad de
  la variable de las franjas); el gráfico muestra la mediana de cada franja (o la media, o el primer estadístico
  elegido) con sus percentiles 25 y 75 (o los 5 y 95, si los estadísticos elegidos los tienen y no los 25 y 75; si no
  tienen ni unos ni otros, ninguna banda).
- **Estadísticas de cada clase**: con una capa categórica como zonas (`zones={'variable': 'BIOME', 'sensor':
  'RESOLVE'}`, sin cortes), cada clase con píxeles en cada polígono es una zona: la variable en cada ecorregión o
  bioma (p. ej. el NDVI de cada bioma de España). `classes` deja solo algunas (`'classes': [12, 13]`). Sus filas tienen
  el código de la clase (`zone`) y su código y nombre (`zone_label`), sin límites (`zone_from` y `zone_to` vacíos), y
  el gráfico, la mediana de cada clase con sus percentiles. Una capa categórica como la variable da la clase mayoritaria de cada zona, sin
  gráfico.
- **Estadísticas de cada uso del suelo**: con un mapa de usos del suelo como zonas (`zones={'landcover': 'CORINE', 'year':
  2018}`, ver [Máscara de usos del suelo](#máscara-de-usos-del-suelo); sin `year`, el último), cada uso general con píxeles en cada
  polígono es una zona, p. ej. la LST de una ciudad y la de los cultivos de alrededor en una sola tabla. `classes` deja
  solo algunos (`'classes': ['built', 'cropland']`). En píxeles más del doble de grandes que los del mapa (el kilómetro de la
  LST de MODIS sobre los 100 m de CORINE), cada píxel es de su uso más frecuente, que puede ocupar menos de la mitad:
  un píxel del borde de una ciudad mezcla varios. La condición de `where` usa otra regla (la mitad o más del
  píxel, para quitarlo con `exclude` o conservarlo con `classes`), así que sus números de píxeles no son los mismos. Un uso
  que `where` o los filtros de píxeles dejan sin píxeles no es una fila: va aparte (`empty_zones`; la línea de comandos, QGIS y la app de Earth Engine los nombran). Los mapas de 10 m (WorldCover,
  Dynamic World) son demasiado finos para los datos de 1 km en regiones grandes: con la LST de MODIS, Dynamic World ya
  falla en una región de 0,7° de ancho y WorldCover en una de 6° (en una de 4° funciona). Usa CORINE o MODIS en ese
  caso. Una diferencia entre dos usos no es solo la del uso: compara altitudes y orientaciones
  parecidas (`where`).
- **Perfil a lo largo de una línea**: el mapa de una variable a lo largo de una línea (del valle a la cumbre, a través
  de un incendio, a lo largo de un río), cortada en tramos de la misma longitud (100 por defecto, de al menos un píxel
  de los datos): cada tramo recibe la media de los píxeles que cruza (a menos de medio píxel de él) y la **elevación**
  media del DEM de Copernicus, para que el gráfico muestre juntas la variable y el relieve. No es para una capa
  categórica: la media de unos códigos en un tramo no es una clase. Sobre el mar, donde la elevación es 0 en toda la
  línea, el gráfico y la tabla no llevan elevación (tampoco la columna del CSV).

## Tendencias estacionales (Mann-Kendall y Sen)

**Valores anuales a partir de los meses** (`deseasonalize: true`, `--deseasonalize`, paso `annual`): el valor de cada
año es la media de los valores mensuales de la climatología más la anomalía media de sus meses (cada mes frente a su
propia media de los años), de modo que cada mes pesa lo mismo y un mes que falta no mueve el año. Sin ello, el valor
anual es la media de las imágenes del año: con la LST de una montaña, sobre todo los días despejados de verano, y un
cambio en los días despejados puede parecer una tendencia. Un año necesita la mitad de los meses con valor. Los
mapas de la tendencia en cada píxel (`trend_map`, `download_trend`, `monitoreo trend-map --deseasonalize`,
`mo_trend_map()`) lo calculan igual en cada píxel: los meses de cada píxel, su climatología y sus anomalías, y un año
donde el píxel tiene la mitad de los meses con valor; en el asistente, el mapa de los píxeles de una tendencia de un
área, y la tendencia del píxel en el que se pincha, lo conservan (y el test de tendencia). Con los días de nieve
(`SCD`, métrica `days`), el valor de un año es entonces la media de los días de nieve de sus meses, no su suma: la
pendiente está en días al mes por año.

**El estadístico sobre la región** (`stat`): las series temporales, las tendencias de un área, las comparaciones, las
anomalías y la recuperación reducen los píxeles de la región con la **media**, salvo que `stat` dé otro (`median`,
`p90`...); la tarjeta del asistente y los informes lo dicen («mean of the pixels (the default)»). La mediana se mueve menos con unos
pocos píxeles extremos (agua, nubes que quedan): en un área de montaña, su NDVI puede diferir en algunas centésimas.

**MODIS en su propia rejilla**: a la resolución de los datos, las estadísticas de una variable de MODIS (series,
tendencias, anomalías, `region_stats`) se calculan en la rejilla sinusoidal de sus productos (píxeles de 231,7, 463,3
o 926,6 m), cada píxel una vez, y no en píxeles de 1000 m de la zona UTM (desde el paquete 0.3.98).

**Datos de píxel grande (clima)**: ERA5-Land, TerraClimate, CHIRPS, SPEIbase, WorldClim, la
clorofila-a del mar de MODIS (4,6 km) y cualquier otro dato de 1 km o más fuera de la rejilla de MODIS se promedian en píxeles hasta 16 veces más finos (unos 700 m para ERA5-Land; menos finos en regiones muy grandes),
sin interpolar: cada píxel del dato pesa según la superficie que ocupa dentro de la región. Hasta el paquete 0.3.150 se
usaban píxeles UTM del tamaño del dato y la media de una región de pocos píxeles dependía de dónde cayera esa rejilla:
la `TMEAN` de ERA5-Land en Ordesa (157 km²) en agosto de 2026 salía 19,4 °C y es 17,7 °C. En 15 áreas protegidas de
montaña, la media anual cambia 0,3 °C de media y hasta 1,1 °C; las tendencias y las anomalías, mucho menos, porque la
diferencia es casi la misma cada año. Una serie calculada antes no se debe unir a otra calculada después.
Igual se calculan sus superficies por clase (`area_by_class`), y las condiciones (`where`) y las franjas de otra
variable se aplican en los píxeles finos. Los mapas, las descargas y los transectos siguen en píxeles del tamaño del
dato, que pueden quedar desplazados hasta medio píxel. `n_pixels` es, para estos datos, aproximadamente la superficie
con dato medida en píxeles del dato (al menos 1): si es 1 o 2, el valor
es el de una o pocas celdas del modelo, no el de la zona. En montaña, además, el relieve del modelo está suavizado y su
temperatura puede diferir en más de un grado de la real.

**El aviso de pocos píxeles**: cuando una región (o una de sus franjas) cubre menos de 10 píxeles de estos datos, las
series, tendencias, comparaciones, anomalías, recuperación, `region_stats` y `area_by_class` lo dicen en sus avisos, con
cuántos tiene aproximadamente cada región (en una serie, los del paso con más), también con una `scale` más fina, que no
añade información. Se cuentan por superficie, en píxeles del tamaño nominal: los de una rejilla en grados son más
pequeños hacia los polos (a 42° N, alrededor de una cuarta parte menos), así que la región puede tocar más. El valor
sigue siendo la media correcta del dato; lo que falta son las diferencias dentro de la región. El límite de 10 es una
convención para todos estos datos, no una prueba estadística: en ERA5-Land, 10 píxeles son unos 1200 km², poco
más que un píxel de ERA5 (31 km), cuya meteorología interpola
([Muñoz-Sabater et al., 2021](https://doi.org/10.5194/essd-13-4349-2021)). Tener más no significa que el dato sea
exacto: compáralo con estaciones meteorológicas si puedes. Los mapas, las descargas, los transectos y la exportación de una
serie a Google Drive no dan este aviso (en la exportación, mira `n_pixels`).

¿Ha cambiado la variable a lo largo de los años, y en qué época del año?

1. Cada año da un valor de cada **parte del año** (`step`):
   - `'annual'`: el año entero (o la temporada de cada año), clave `all`.
   - `'monthly'`: los 12 meses, claves `m01` (enero) ... `m12`.
   - `'16-day'`: 23 bloques de 16 días desde el 1 de enero (días 1-16, 17-32... 353-366), claves `p01` ... `p23`.

   El CSV de la tabla tiene, tras `region`, la columna `part`: la parte como número (el mes 1-12, el bloque 1-23, o 0
   para el año), el `part` del mapa de esa parte (`trend_map`, `download_trend`, `monitoreo trend-map --part`).

   Ese valor es la métrica (`metric`, la media por defecto) de las imágenes de esa parte en ese año: en la tabla, el
   estadístico (`stat`) de la región; en el mapa, en cada píxel.
2. La tendencia de cada parte se calcula sobre sus valores anuales:

   | Columna o banda | Significado |
   |---|---|
   | `n` | años con datos (al menos 2; mejor 8-10 o más) |
   | `tau` | τ de Kendall: S / (n(n−1)/2), de −1 (siempre baja) a 1 (siempre sube); en los mapas, S se cuenta par a par como en las tablas (no con la τ-b de Earth Engine, que con valores empatados, como días o recuentos, daba tendencias significativas de más) |
   | `z` | Z de Mann-Kendall: (S − signo(S)) / √(n(n−1)(2n+5)/18), con S = τ·n(n−1)/2 (pares de años que suben menos los que bajan); aproximación normal con la corrección de continuidad, sin corrección por empates |
   | `p_value` | p-valor bilateral de Z: 2·(1 − Φ(\|Z\|)) |
   | `significant` | `p_value < alpha` (0,05 por defecto) |
   | `slope` | pendiente de Sen: la mediana de las pendientes entre cada par de años (unidades de la variable por año) |
   | `intercept` | valor de la recta de Sen en el primer año del periodo |

`n` es el número de años con datos de cada píxel o región, no el del periodo.

**La corrección de continuidad.** S solo toma unos pocos valores enteros, y sin la corrección la aproximación normal
encuentra demasiadas tendencias significativas con pocos años. Sin tendencia y con valores independientes, la
proporción de series significativas con α = 0,05 era del 8,3 % con 4 años, 5,6 % con 6 y 6,1 % con 8; con la corrección
es del 0 %, 1,7 % y 3,1 % (cálculo exacto, todas las ordenaciones posibles de los valores). Desde 9 años las dos dan
un 4-5 %. Por eso una tendencia de 4 años o menos nunca es significativa con 0,05 (la pendiente sí se da), y con menos
de unos 8 años los p-valores toman tan pocos valores que la FDR de un mapa apenas encuentra píxeles significativos. Es
la corrección de pyMannKendall (Hussain y Mahmud, 2019, [doi:10.21105/joss.01556](https://doi.org/10.21105/joss.01556))
y la de las tendencias de `recovery_metrics`; MonitorEO la aplica en las tendencias desde la versión que sigue a v0.3.135.

**Los años que necesita cada píxel (`min_years`).** En un mapa, unos píxeles tienen datos todos los años y otros, junto a la
costa o en una isla, solo dos o tres. La pendiente de tan pocos años es sobre todo ruido: en el mar de Alborán (clorofila de
MODIS-Aqua, de febrero a abril, 2003-2025) los 43 píxeles con menos de 8 años daban pendientes de −0,56 a +1,23 mg m⁻³ por
año, los otros 2.604 de −0,11 a +0,23, y esos 43 ensanchaban los colores del mapa de ±0,039 a ±0,057. Por eso los mapas
(`trend_map`, `download_trend`) y las clases de la tendencia (`area_by_class` con `trend`) dejan fuera los píxeles con datos
en menos de `min_years` años:

- **Por defecto**, 8 o la mitad de los años con datos del periodo si son menos de 16, y al menos 3. El mapa de los años con datos (`output='n'`)
  los muestra todos, desde 2.
- **Cuántos quedan fuera** lo dicen un aviso, el README del resultado y `few_years` (`min_years`, `left_out` y `m`, los
  píxeles con datos). En una región muy grande se cuenta en 20.000 puntos al azar.
- **Para cambiarlo**: `min_years=12` en Python y R, `--min-years 12` en la línea de comandos, **Years with data** (en **Trends**)
  en QGIS y **Años con datos de cada píxel (mapa)** en la app de Earth Engine.
- **Lo que no garantiza**: es un filtro de valores extremos, no una prueba de que la pendiente sea fiable. Cuenta los años, no cómo
  se reparten: 8 años seguidos al principio del periodo pasan el filtro. Mira `n` antes de comparar píxeles.
- Con menos de 5 años con datos, un aviso dice que ninguna tendencia puede ser significativa.

Interpretación: una pendiente de +0,0019 NDVI/año con p = 0,005 en agosto de 2005 a 2024 es un aumento de unas
0,036 unidades de NDVI en 19 años, poco probable por azar. Un p-valor alto no prueba que no haya cambio: con pocos
años o mucha variabilidad, el test no tiene potencia para verlo.

### Valores anuales autocorrelacionados: MK-AR1, Hamed-Rao y TFPW

Los valores anuales dependen a menudo de los de los años anteriores: la vegetación se recupera despacio después de un
incendio, varios años secos vienen seguidos. Esa correlación serial (autocorrelación) hace que el test de Mann-Kendall
encuentre tendencias significativas de más.

**Las tablas de tendencias dan siempre dos valores p**: `p_value`, el del test elegido (Mann-Kendall por defecto), y `p_ar1`,
el de **MK-AR1**, el mismo test corregido por cuánto depende cada año del anterior (`phi`, φ, de 0, nada, a 0,99). Léelos
juntos:

| `p_value` | `p_ar1` | Cómo leerlo |
|---|---|---|
| < 0,05 | < 0,05 | la tendencia resiste la corrección |
| < 0,05 | ≥ 0,05 | **no la des por demostrada**: años parecidos seguidos pueden imitarla. Un **aviso** dice cuáles son |
| ≥ 0,05 | ≥ 0,05 | los datos no muestran una tendencia, lo que no prueba que no la haya |
| ≥ 0,05 | < 0,05 | con Mann-Kendall no ocurre; con TFPW o Hamed-Rao, los dos tests no coinciden y la tendencia es dudosa |

`significant` sigue siendo el de `p_value`. La opción `test` (`--test` en la línea de comandos, **Test** en el
complemento de QGIS y la app de Earth Engine) elige el test de todas las tendencias (tabla, mapa, GeoTIFF y áreas por
clase de tendencia). En los mapas la corrección es opcional: solo se aplica con `test='mk-ar1'`.

| `test` | Test | Qué cambia |
|---|---|---|
| `'mk'` (por defecto) | Mann-Kendall | nada: el test de arriba |
| `'mk-ar1'` | MK-AR1: Mann-Kendall con la varianza de Hamed y Rao (1998) para años que dependen del anterior | la varianza del test se multiplica por n/n\* (columna `n_ratio`), calculado de φ; cambian `z` y `p_value`, no `tau`. **La recomendada** si quieres corregir |
| `'hamed-rao'` | Mann-Kendall modificado por Hamed y Rao (1998) | la varianza del test se multiplica por n/n\* (columna `n_ratio`), de la autocorrelación de los rangos de los valores sin su tendencia; cambian `z` y `p_value`, no `tau` |
| `'tfpw'` | preblanqueo sin tendencia (*trend-free pre-whitening*, Yue et al., 2002) | el test se calcula sobre los valores sin su autocorrelación de retardo 1 (columna `r1`); cambian `tau`, `z` y `p_value` |

- **MK-AR1**: se quita a los valores la tendencia de Sen y se calcula la autocorrelación de los años seguidos, r. Con pocos años
  r sale demasiado baja, así que se corrige: φ = (n·r + 2) / (n − 4), entre 0 y 0,99 (el sesgo de
  [Marriott y Pope, 1954](https://doi.org/10.1093/biomet/41.3-4.390), y de
  [van Giersbergen, 2005](https://doi.org/10.1016/j.econlet.2005.05.013), con tendencia). Si cada año depende solo del
  anterior (un proceso autorregresivo de orden 1, AR(1)), la autocorrelación de los rangos a k años es (6/π)·asen(φᵏ/2)
  ([Hamed y Rao, 1998](https://doi.org/10.1016/S0022-1694(97)00125-X)), y
  n/n\* = 1 + 2 / (n(n−1)(n−2)) · Σ (n−k)(n−k−1)(n−k−2) · (6/π)·asen(φᵏ/2). Z es el de Mann-Kendall dividido por √(n/n\*):
  la tendencia nunca sale más significativa que con Mann-Kendall. Necesita 8 años con datos: con menos, φ no se puede estimar.
- **Hamed-Rao**: se ordenan los valores sin su tendencia (valor − pendiente de Sen × año) y se calcula la
  autocorrelación r_k de esos rangos para cada retardo de k años; solo cuentan los significativos (|r_k| > 1,96/√n),
  de los retardos 1 a n − 3:
  n/n\* = 1 + 2 / (n(n−1)(n−2)) · Σ (n−k)(n−k−1)(n−k−2) r_k (Yue et al., 2002, ec. 13). Z es el de Mann-Kendall dividido
  por √(n/n\*): n/n\* > 1 (autocorrelación positiva) hace la tendencia menos significativa. Con pocos años, n/n\* puede
  salir 0 o negativo: no se usa (n/n\* = 1, el test de Mann-Kendall).
- **TFPW**: se quita a los valores la tendencia de Sen (X′ = valor − pendiente × año), se les quita su autocorrelación
  de retardo 1, r1 (Y′ = X′(año) − r1·X′(año − 1)), se les devuelve la tendencia (Y = Y′ + pendiente × año) y se
  calcula el test de Mann-Kendall sobre Y, que tiene un año menos. Se aplica siempre, sea cual sea r1. Con un r1 alto
  puede hacer una tendencia más significativa de lo que la hace Mann-Kendall (p. ej., Z de 1,8 a 4,8 con r1 = 0,72 en
  un píxel de 24 años de NDVI de MODIS): parte de la tendencia se toma por autocorrelación y se devuelve como tendencia
  (Hamed, 2009, [doi:10.1016/j.jhydrol.2009.01.040](https://doi.org/10.1016/j.jhydrol.2009.01.040)). Por eso no
  sirve para descartar tendencias falsas.
- **La pendiente de Sen y el valor inicial** son los mismos con todos los tests (los de los valores). `n` es siempre
  los años con datos.
- La autocorrelación es la de [pyMannKendall](https://doi.org/10.21105/joss.01556) (Hussain y Mahmud, 2019):
  Σ (a(t) − m)(a(t+k) − m) / Σ (a(t) − m)². Los retardos son años del calendario: un año sin datos no une los años de
  antes y de después. Con todos los años, los resultados son los de pyMannKendall y del paquete de R modifiedmk, salvo
  que Z se calcula como arriba (sin las correcciones de continuidad y de empates).
- Una corrección necesita al menos 3 años con datos (8 la de MK-AR1), y con pocos años la autocorrelación se estima mal: mejor
  10 años o más. Los mapas con una corrección tardan más: MK-AR1, de 4 a 8 veces lo que Mann-Kendall, y Hamed-Rao, que
  compara cada par de años en cada píxel, puede no terminar en áreas grandes.

**Por qué MK-AR1 y no las otras.** Hamed-Rao y TFPW están programados como en sus artículos, pero con las series cortas de los
satélites encuentran más tendencias falsas que Mann-Kendall mientras los años dependan poco entre sí, y el programa **avisa**
si los eliges. Porcentaje de series simuladas de 26 años **sin** tendencia que salen significativas (p < 0,05; lo correcto es
5 %):

| Dependencia entre años (φ) | Mann-Kendall | Hamed-Rao | TFPW | MK-AR1 |
|---|---|---|---|---|
| 0 | 5 % | 8 % | 5 % | 4 % |
| 0,3 | 13 % | 16 % | 14 % | 6 % |
| 0,6 | 29 % | 26 % | 35 % | 9 % |

**Límites de MK-AR1**, antes de fiarte de su p:

- **Es una combinación nuestra** de piezas publicadas (la varianza de Hamed y Rao y la corrección del sesgo de φ). No la
  hemos encontrado publicada así: cítala como «Mann-Kendall con la varianza de Hamed y Rao (1998) para un AR(1)» y di cómo
  se calculó φ.
- **Ve menos tendencias verdaderas.** Con 26 años, φ = 0,15 y un cambio total de 2 desviaciones típicas, encuentra el 63 % y
  Mann-Kendall el 78 %. Una p_ar1 alta no prueba que no haya tendencia.
- **No sirve para cambios bruscos** (un incendio, una tala, una presa). Un escalón hacia el final de la serie parece
  dependencia entre años: con uno de 5 desviaciones típicas en los últimos 6 de 26 años encuentra el 12 % y Mann-Kendall el 82 %. Mira la gráfica y usa
  [el mayor cambio de cada píxel](#el-mayor-cambio-de-cada-píxel-landtrendr).
- **Con mucha dependencia tampoco basta**: deja un 9 % de falsas con un φ real de 0,6 y un 12 % con 0,8. Si cada año depende
  también del de dos años antes, un 17 % (autorregresivo de orden 2 con coeficientes 0,3 y 0,3) o un 28 % (0,4 y 0,4). Un aviso
  dice qué tendencias tienen un φ estimado de más de 0,6, pero con pocos años φ se estima mal y sale casi siempre menor: **que no
  avise no lo descarta**.
- **No corrige** la [prueba de homogeneidad](#tendencia-común-de-varias-series-kendall-estacional-y-regional) de las series, ni la
  autocorrelación espacial de los píxeles.

### ¿Cambia la tendencia dentro del periodo?

Una sola pendiente para todo el periodo no dice **cuándo** ocurrió el cambio: una variable que subió durante 15 años y luego se quedó
quieta tiene una tendencia significativa, y sería un error decir que sigue subiendo. Con **20 años con datos o más**, toda tabla de
tendencias prueba además si cambia la pendiente, y un **aviso** lo dice con palabras:

> la tendencia cambia dentro del periodo (p_change < 0,05): subió hasta alrededor de 2000 (+0,0066 por año) y no tiene tendencia
> significativa desde entonces (+0,000032 por año), pero un escalón brusco en 1999 encaja al menos igual de bien.

(Es el albedo de verano de Landsat en El Ejido, de 1985 a 2026. La pendiente de todo el periodo, +0,0026 por año, no describe ninguna de las
dos partes. El albedo pasó de 0,31 en 1998 a 0,37 en 1999, el primer verano de Landsat 7: solo con estos datos no se puede distinguir una
subida que se paró de un salto. Las dos lecturas dicen lo mismo de hoy: no sube desde alrededor de 2000.)

| Columna | Qué es |
|---|---|
| `p_change` | el valor p del cambio de pendiente (nunca se da por debajo de 0,001, así que con un `alpha` de 0,001 o menos no se da ningún cambio). Vacía con menos de 20 años |
| `change_year` | el último año antes del cambio, **aproximado**. Esta columna y las siguientes están vacías si `p_change` no es menor que `alpha` |
| `slope_until`, `p_until` | la pendiente de Sen hasta ese año y su valor p |
| `slope_since`, `p_since` | la pendiente de Sen después y su valor p: **lo que pasa ahora** |
| `value_until`, `value_since` | el valor de cada una de esas dos rectas en `change_year`, para dibujarlas |
| `step_year` | el primer año después de un **escalón brusco** (un salto de un año al siguiente) que encaja al menos igual de bien que el cambio de pendiente: puede que fuera eso |

La gráfica dibuja la recta de todo el periodo a trazos y las de las dos partes continuas.

| `p_change` | `p_since` | Cómo leerlo |
|---|---|---|
| < 0,05 | < 0,05 | la tendencia sigue, a otro ritmo o en sentido contrario: da `slope_since` |
| < 0,05 | ≥ 0,05 | los datos no muestran una tendencia desde alrededor de ese año, lo que no prueba que nada cambie |
| ≥ 0,05 | (vacía) | no se demuestra un cambio: la pendiente de todo el periodo es el mejor resumen, aunque puede escaparse una parada reciente |

**Cómo se calcula.** Se comparan dos modelos: una sola recta y una recta en dos partes que se unen en un año c, como hacen
[Beaulieu et al. (2024)](https://doi.org/10.1038/s43247-024-01711-1) con el calentamiento de la Tierra. Los errores pueden depender de los
del año anterior (un proceso autorregresivo de orden 1, AR(1), con un φ estimado de los residuos de la recta en dos partes,
(n·r + 4) / (n − 8), entre 0 y 0,95). Se prueba cada año c que deje al menos 8 años con datos a cada lado, y se toma el que tiene el
mayor estadístico t del cambio de pendiente. Como ese año **se elige con los datos**, el valor p de una prueba t normal sería demasiado
bajo ([Davies, 1987](https://doi.org/10.1093/biomet/74.1.33)): `p_change` compara el estadístico con los mayores de entre 60 000 y
100 000 series simuladas sin cambio. `p_until` y `p_since` son los de Mann-Kendall corregidos como MK-AR1 con el φ de toda la serie,
porque cada parte tiene muy pocos años para estimar el suyo.

También se ajusta una recta con una sola pendiente y un salto, que tiene los mismos parámetros (3 años con datos o más a cada lado, el mismo φ).
Si su suma de cuadrados no es mayor que la del cambio de pendiente, `step_year` tiene su año y el aviso lo dice.

**Por qué no el test de Pettitt**, el habitual para un punto de cambio: pregunta si cambia *algo*, no si cambia la *tendencia*. En
simulaciones encuentra un «cambio» en medio del 98 al 100 % de las tendencias rectas (4 desviaciones típicas en total), y en el 11 al
42 % de las series sin ningún cambio cuyos años dependen entre sí (φ de 0,3 a 0,6; ver también
[Serinaldi y Kilsby, 2016](https://doi.org/10.1007/s00477-015-1041-5)).

**Límites**, antes de fiarte (porcentajes de simulaciones):

- **Encuentra cambios fuertes y antiguos, no los recientes.** Una subida de 5 desviaciones típicas que se para tras el 40 % de 42 años se
  encuentra en el 86 % de las series con φ 0,3, pero en el 26 % si se para tras el 70 %; con 26 años, el 65 % y el 13 %. Aunque no
  haya aviso, la tendencia puede haberse parado en los últimos años.
- **Cambios falsos**: del 1 al 5 % con φ de hasta 0,45, del 6 al 7 % con 0,6 y del 8 al 10 % con 0,75 y un 17 % con 0,9; del 6 al 21 % si cada año depende también
  del de dos años antes (coeficientes de 0,2 y 0,2 a 0,4 y 0,3). En una tabla con muchas tendencias (12 meses, varias regiones) alguna cambia por azar: el aviso dice unas cuántas.
- **El año es aproximado**: el 80 % de las veces, a 3 a 7 años como mucho del verdadero, y a 11 en el peor caso probado (φ 0,6 y una parada reciente). No lo atribuyas a un suceso de ese mismo año sin
  otras pruebas.
- **`p_since` es algo optimista**, porque el año se eligió con los mismos datos: cuando nada cambia desde entonces, es menor que 0,05 en el
  4 al 13 % de las series con φ de hasta 0,3, y hasta en el 19 % con 0,6. Para responder «¿sigue subiendo?» con un valor p que no dependa de esa elección, calcula la tendencia de un
  periodo reciente fijado de antemano.
- **Un escalón brusco puede pasar por un cambio de pendiente** (un incendio, una tala, un invernadero nuevo, otro sensor). Con un escalón de 3
  desviaciones típicas al 20 o al 80 % de 42 años, `p_change` es menor que 0,05 en el 75 al 80 % de las series con φ 0 y en alrededor del 50 % con 0,3; en
  medio de la serie, en el 1 %. `step_year` nombra del 65 al 95 % de esos escalones, pero también sale en el 12 al 25 % de las subidas reales que se paran al
  40 % del periodo, y en el 30 al 50 % de las que se paran al 70 %: quiere decir que estos datos no distinguen una cosa de otra, no que fuera un
  escalón. Mira los valores anuales y usa [el mayor cambio de cada píxel](#el-mayor-cambio-de-cada-píxel-landtrendr).
- **Supone un cambio como mucho**, y no sabe su causa: un cambio de satélite o del número de imágenes puede imitarlo.
- No se calcula en cada píxel de los mapas de tendencia ni en las [diferencias entre zonas](#tendencias-por-zonas-depende-la-tendencia-de-la-altitud).

### ¿Depende la tendencia de la métrica de cada año?

El valor de un año resume todas sus imágenes, y se puede resumir con la **media** o con la **mediana**. Las dos son razonables, y a
veces no cuentan lo mismo. Ejemplo: la vegetación (WAVI de Sentinel-2) de los humedales de CORINE en las Marismas de Santoña, del 1 de julio al 30 de
septiembre, 2017 a 2026:

| Métrica de cada año | Pendiente de Sen por año | p (Mann-Kendall) |
|---|---|---|
| media | +0,0022 | 0,032 |
| mediana | −0,0005 | 0,86 |

Con la media hay una tendencia «significativa»; con la mediana, ninguna. Por eso, con el paso **anual** y la métrica media o mediana, toda tabla
de tendencias calcula también la de la otra, con los mismos años, y un **aviso** lo dice si el resultado cambia:

> el signo de la pendiente depende de cómo se resumen las imágenes de cada año: media +0,0022 por año (p = 0,032), mediana −0,00054 por año
> (p = 0,86). Una pendiente con p >= 0,05 no es una tendencia en sentido contrario, pero la significativa depende de esa elección (...)

| Columna | Qué es |
|---|---|
| `other_metric` | la otra métrica: `median` si pediste la media, `mean` si pediste la mediana |
| `slope_other`, `p_other` | la pendiente de Sen y el valor p con ella |

| Qué pasa | Cómo leerlo |
|---|---|
| Las dos dicen lo mismo (sin aviso) | la tendencia no depende de esta elección. No prueba que sea real: puede fallar por otras causas |
| Solo una es significativa, con el mismo signo | **indicio débil**, no una contradicción: 0,04 y 0,06 son casi la misma evidencia ([Gelman y Stern, 2006](https://doi.org/10.1198/000313006X152649)). Da las dos |
| Cambia el signo y al menos una es significativa | no la des como un cambio del lugar. Mira los valores de cada año y de cada día: suele haber pocas imágenes que pesan mucho (nubes sin filtrar, bruma, la marea, una inundación) o años con imágenes de otras fechas |

**No elijas la métrica por su valor p.** Probar las dos y dar solo la que sale significativa aumenta las tendencias falsas. Decide antes cuál
usas, y da la otra como comprobación.

**Qué métrica usa cada herramienta por defecto, y por qué.**

- **Las series, las tendencias (tabla y mapa) y `compare_series` usan la media.** Usa todas las imágenes, así que con pocas al año y errores sin valores
  extremos varía menos que la mediana (con errores normales y muchas imágenes, la varianza de la mediana es π/2, 1,57 veces la de la media). Y los promedios se
  encadenan: la media de los píxeles de la media de cada píxel es fácil de interpretar. A cambio, una sola imagen mala la mueve.
- **Los mapas de un periodo y `compare_map` usan la mediana.** En un mapa cada píxel se ve, y una nube sin filtrar en una imagen deja una mancha en la media. La
  mediana la ignora mientras las imágenes malas de ese píxel sean menos de la mitad; por eso es habitual en las composiciones de imágenes
  ([Flood, 2013](https://doi.org/10.3390/rs5126481)).
- Por eso la tabla de una comparación y su mapa pueden no coincidir. Para compararlos, pide la misma `metric` en los dos.

**Con qué frecuencia cambia el resultado.** En 30 series reales (10 lugares de España; NDVI de Sentinel-2, y NDVI y albedo de Landsat; julio a septiembre),
28 dijeron lo mismo con las dos, en 2 solo una fue significativa y en ninguna cambió el signo. En series simuladas con la misma tendencia en las dos
métricas (10 y 30 años, 4 y 15 imágenes al año, un 10 % de imágenes con valores demasiado bajos), solo una fue significativa en el 0 a 26 % de las series, sobre todo si la
tendencia es débil para los años que hay; el signo cambió, con alguna significativa, en menos del 0,2 %. Así que un cambio de signo es raro por azar y merece mirarse; un
cruce de p = 0,05, no.

**Límites.**

- Solo compara la media y la mediana de cada año, no el estadístico de los píxeles de la región (`stat`), los filtros, las fechas ni el tamaño del píxel.
- Que las dos coincidan no descarta que las dos fallen: si más de la mitad de las imágenes de un año tienen el mismo problema, la mediana también lo tiene.
- El aviso no prueba que las dos tendencias sean distintas. En Santoña, la tendencia de la diferencia de cada año entre la media y la mediana tampoco es
  significativa (p = 0,21): diez años no bastan para saberlo.
- No se calcula con los pasos mensual y de 16 días, ni con otras métricas (máximo, suma, percentiles), ni con las variables de una imagen o una métrica al año (GPP, nieve).
  Tampoco, salvo que lo pidas con `check_metric=True`, con el clima, que no tiene huecos por nubes, ni con los datos dados por su ID, que pueden ser totales.
- Cuesta: Earth Engine calcula los valores de cada año dos veces, a la vez. `check_metric=False` (`--no-check-metric`) lo quita. QGIS y las apps lo hacen siempre.

### Tendencias por zonas: ¿depende la tendencia de la altitud?

Que una tendencia sea significativa por debajo de 2400 m y no por encima **no demuestra** que solo cambien las zonas bajas: un
p-valor de 0,03 y otro de 0,09 pueden venir de la misma pendiente con un poco más de ruido («la diferencia entre
*significativo* y *no significativo* no es en sí misma estadísticamente significativa», [Gelman y Stern,
2006](https://doi.org/10.1198/000313006X152649)). En 4000 simulaciones de tres zonas con **la misma** tendencia durante 26
años, unas zonas salieron significativas y otras no en el 25 a 73 % de los casos. Lo que responde a la pregunta es la
tendencia de la **diferencia** entre las zonas.

Con `zones`, la tabla de tendencias da las dos cosas: una fila por zona, y la tendencia de la diferencia de cada año entre
cada par de zonas (`zone_differences`). Las zonas son las de los [gradientes](#gradientes-franjas-de-altitud-y-perfiles): las
franjas de una variable (`{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}`), las clases de una capa
categórica o los usos del suelo de un mapa (`{'landcover': 'CORINE', 'year': 2018}`).

| Herramienta | Cómo |
|---|---|
| Python, servidor MCP | `trend_table(..., zones={...})` |
| Línea de comandos | `monitoreo trend ... --zones '{...}'` |
| R | `mo_trend_table(..., zones = list(...))` |
| QGIS | **Trends**, **Table by zones** (Tabla por zonas), con las franjas de **Gradients** |
| App de Earth Engine | **Tendencias**, **por las franjas de Gradientes** |
| Asistente | pregúntale: «¿depende el cambio de la altitud?» |

Cómo se calcula:

1. El valor de cada año en cada zona (la media de sus píxeles, u otro `stat`), como en una tabla de esa zona sola.
2. Para cada par de zonas, la diferencia de cada año: el valor de la primera (`zone`) menos el de la segunda (`other_zone`),
   solo en los años con valor en las dos (`n`).
3. La tendencia de esas diferencias, con la misma prueba (`test`) y la pendiente de Sen. Es una prueba **pareada**, la idea de
   [Santer et al. (2000)](https://doi.org/10.1029/1999JD901105) para series de temperatura: lo que las zonas comparten (un
   invierno nivoso en todas las franjas) se cancela, así que ve diferencias más pequeñas que comparar las dos pendientes con
   sus errores.
4. Con varios pares, alguna diferencia saldría significativa por azar: en las mismas simulaciones, en el 12 % de los casos con
   tres zonas. `p_adjusted` corrige los p-valores de los pares de cada región y parte del año con
   [Holm (1979)](https://www.jstor.org/stable/4615733), y `significant` es `p_adjusted < alpha` (del 3 al 4 % de los casos).
   Cada región y parte del año se prueba aparte: con doce meses, espera alguna diferencia por azar en una de cada tres tablas,
   más o menos, y la nota de debajo de la tabla lo dice.
5. Con `deseasonalize`, la diferencia de un año es la de los meses con valor en las dos zonas: un mes que solo tiene una de
   ellas no parece una diferencia.
6. **Zonas pequeñas.** La tabla trae la superficie de cada zona (`zone_ha`, y `zone_percent` de las zonas de su región). Una zona
   con menos del 1 % de esa superficie, o con menos de 30 píxeles del mapa de las zonas (30 ha con CORINE, 2,7 ha con la
   altitud de Copernicus), está en la tabla pero no en los pares, y un **aviso** la nombra (también en `small_zones`): cada par
   más hace más estricta la corrección de los demás. En simulaciones de cuatro zonas y dos diminutas durante 42 años, una zona
   cuya tendencia se aparta 0,03 desviaciones típicas al año se detecta en el 26 % de los casos con las diminutas en los pares y
   en el 41 % sin ellas, con las mismas diferencias falsas (3,5 %). El límite depende solo del tamaño y está fijado de antemano.
   Es una convención, no una prueba. Si quedaran menos de dos zonas, se comparan todas. Para compararlas todas en el paquete, la
   línea de comandos, el servidor MCP y R, añade `'all_pairs': True` a `zones`, y decídelo antes de mirar los p-valores.

**Un ejemplo.** La temporada de nieve del Parque Nacional de Aigüestortes (WDPA 196014) con MODIS, de octubre a mayo, de
2000-2001 a 2025-2026 (`SCD`, los días con nieve, en las franjas por debajo de 2000 m, de 2000 a 2400 m y por encima):

| Zona | Pendiente de Sen (días/año) | p |
|---|---|---|
| menos de 2000 m | −1,23 | 0,034 |
| 2000 a 2400 m | −1,31 | 0,028 |
| 2400 m o más | −0,74 | 0,086 |

| Diferencia | p | p corregida (Holm) |
|---|---|---|
| menos de 2000 m − 2000 a 2400 m | 0,57 | 1,0 |
| menos de 2000 m − 2400 m o más | 0,86 | 1,0 |
| 2000 a 2400 m − 2400 m o más | 0,31 | 0,93 |

Leyendo solo la primera tabla, la temporada de nieve se acortaría «solo por debajo de 2400 m». La segunda no demuestra que las
zonas sean distintas: los datos son compatibles con una temporada más corta en todo el parque.

Comprueba que la respuesta no depende de un año ni de las fechas de la temporada. Con el día de fusión (`SMOD`) de octubre a
junio, la p corregida de 2000 a 2400 m frente a 2400 m o más es 0,066 con las 26 temporadas, 0,043 sin la última y 0,37 con una
temporada hasta julio: un resultado así no es un hallazgo. La temporada debe acabar, además, después de la fusión en todas las
zonas.

**Cómo leerlo**

- `significant` verdadero: hay pruebas de que las tendencias de esas dos zonas son distintas, si `p_ar1_adjusted` también está por
  debajo de `alpha`; si no lo está, es solo un indicio. Su `slope` dice cuánto, en las unidades de la
  variable por año (negativa: la primera zona baja más, o sube menos, que la segunda).
- `significant` falso: **no se demuestra** que sean distintas. No prueba que sean iguales: con pocos años la prueba solo ve
  diferencias grandes.
- La pendiente de la diferencia se parece a la diferencia de las dos pendientes, pero no es igual (son medianas).

**Sus límites**

- Los años que dependen de los anteriores dan diferencias de más, como en cualquier Mann-Kendall: el 15 % en vez del 5 % con
  una autocorrelación de 0,3 y el 38 % con 0,6. Por eso
  `zone_differences` trae también `p_ar1` (MK-AR1, ver [más arriba](#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw)) y
  `p_ar1_adjusted`, corregido con Holm: con él, el 7 y el 10 %. La nota (`zones_note`) dice «es distinta» cuando alguna
  diferencia la resiste y «podría ser distinta», un indicio, cuando no la resiste ninguna, y un **aviso** dice cuántas no la resisten.
  `'hamed-rao'` (el 22 y el 37 %, y el 12 % sin autocorrelación) y `'tfpw'` (el 17 y el 48 %) no lo resuelven (simulaciones de
  26 años y tres zonas). Si las
  diferencias vienen en rachas de años, toma el resultado como un indicio, no como una prueba.
- Con menos de seis años y tres zonas, ni la diferencia más clara saldría significativa; la nota lo dice.
- Sin `deseasonalize`, el valor de un año es el de las imágenes que tiene cada zona. Si las nubes o la nieve dejan fechas
  distintas en las zonas altas y eso cambia con los años, parte de la diferencia es la de las fechas.
- La diferencia está en unidades absolutas: una zona con 30 días de nieve no puede perder tantos como una con 200. Una
  tendencia distinta en días puede ser la misma en porcentaje.
- Dos zonas se diferencian en más que la altitud (orientación, vegetación, pendiente): la prueba dice que sus tendencias son
  distintas, no por qué.
- Elige los cortes antes de ver las tendencias: probar varios hasta que uno sea significativo encuentra diferencias que no hay.
- Las zonas de una variable con fechas son las de su mapa de todo el periodo, los mismos píxeles todos los años.
- `seasonal` (el Kendall estacional) se da para cada zona; el regional no, porque las zonas son partes de una misma área.

Para el aula: calcula las tres tendencias de una montaña por franjas, pregunta qué franjas cambian y enseña después la tabla de
las diferencias. Sirve de ejercicio sobre lo que un p-valor no dice, con el [calentamiento dependiente de la
altitud](https://doi.org/10.1038/nclimate2563) (Pepin et al., 2015) de fondo.

### Tendencia común de varias series: Kendall estacional y regional

Las tablas de tendencias (`trend_table`, `monitoreo trend`, `mo_trend_table()`) añaden dos pruebas que combinan los
Mann-Kendall de varias series en una sola tendencia:

- **Kendall estacional** (*seasonal Kendall*, [Hirsch et al., 1982](https://doi.org/10.1029/WR018i001p00107)), con
  paso `monthly` o `16-day`, en cada región (`seasonal`): ¿hay una tendencia del año entero, sin el ciclo estacional?
  Cada mes se compara solo con el mismo mes de los otros años (enero con enero), así que la estacionalidad no
  interviene, y se suman las S de Mann-Kendall de los meses.
- **Kendall regional** ([Helsel y Frans, 2006](https://doi.org/10.1021/es051650b)), con dos o más polígonos en la
  región, en cada parte del año (`regional`): ¿hay una tendencia común de todos los lugares? Detecta un cambio
  extendido aunque ningún polígono solo tenga años suficientes para que su tendencia sea significativa.

Cómo se calcula: S = suma de las S de las series (las que tienen al menos 2 años con valor), z = (S − signo(S)) / √varianza
(con la **corrección por continuidad** de Hirsch et al., 1982) y la pendiente es la **mediana de las pendientes entre
pares de años dentro de cada serie** (la pendiente de Sen estacional o regional, en unidades por año). La varianza se da
de dos formas, y por eso hay dos valores p:

| Columna | Varianza | Supone |
|---|---|---|
| `p_independent` | suma de las varianzas de las series (corregidas por empates) | series independientes |
| `p_corrected` | más sus covarianzas, con el estimador de Dietz y Killeen como lo usan [Hirsch y Slack (1984)](https://doi.org/10.1029/WR020i006p00727) con años sin dato | series correlacionadas |

Los meses de un mismo año, o los lugares vecinos, **están correlacionados**: un año seco baja el NDVI de todos. Entonces
`p_independent` encuentra tendencias que no existen: en simulaciones sin tendencia, con 12 meses y una perturbación anual
común, `p_independent` < 0,05 salió en un 49 % de los casos y `p_corrected` < 0,05 en un 4–5 % (6, 12 y 20 años, 400
simulaciones cada uno). Por eso `significant` es el de `p_corrected`. Las covarianzas se estiman de los propios años:
con pocos años (menos de unos 10) son ruidosas, y `p_corrected` también, que puede quedar incluso por debajo de
`p_independent`: las herramientas que muestran estos tests **avisan** con menos de 10 años, y solo hay que fiarse de una
tendencia común si las dos son bajas. En el NDVI mensual de MODIS de dos cuadros de
Sierra Nevada (2005–2020), el oeste daba p = 0,0003 suponiendo meses independientes y p = 0,063 con sus covarianzas.

<a id="un-lugar-y-su-control"></a>**Un lugar y su control: ¿son distintas sus tendencias?** Con una región de dos a cuatro polígonos (un lugar y su [anillo
de control](#el-anillo-de-control), dos parques), la tabla de tendencias da también la tendencia de la diferencia de cada año
entre cada par de ellos: `region_differences`, de `region` menos `other_region`, calculada como la de las
[zonas](#tendencias-por-zonas-depende-la-tendencia-de-la-altitud) (años pareados, pendiente de Sen, MK-AR1), con Holm sobre todos
los pares y partes del año, porque de ellos se lee una sola respuesta,
y `regions_note`, que dice lo que permiten afirmar:

| La nota dice | Cuándo | Cómo leerlo |
|---|---|---|
| La tendencia es distinta | `p_adjusted` y `p_ar1_adjusted` menores que `alpha` (con menos de 8 años no se puede calcular MK-AR1, y la nota lo dice) | hay indicios de que las pendientes son distintas |
| La tendencia podría ser distinta | solo `p_adjusted` | un indicio débil: no se sostiene si cada año depende del anterior |
| No se demuestra que la tendencia cambie | ninguna | no se demuestra, que no es lo mismo que ser iguales |

Compara las pendientes, y la prueba de homogeneidad que sigue compara lo constantes que son las tendencias. En simulaciones
de dos regiones con la misma pendiente, una de ellas con el triple de ruido que la otra, la prueba de homogeneidad encontró una
diferencia en el 23 % de los casos con 26 años y en el 68 % con 42 (el 10 % si comparten casi toda su variación), y la tendencia
de la diferencia en el 4 %. Por eso, con dos a cuatro regiones, el aviso de la prueba de homogeneidad dice lo que la diferencia
respalda. Con más regiones hay demasiados pares y queda solo la prueba de homogeneidad, como con dos polígonos del mismo nombre. Con una autocorrelación de 0,6, la
diferencia da entre el 28 y el 52 % de diferencias falsas con Mann-Kendall y entre el 5 y el 12 % con MK-AR1. Que la tendencia de un lugar y la de su control
sean distintas no dice por sí solo la causa: antes tenían que parecerse.

**¿Comparten las series la tendencia?** Una tendencia común puede ser significativa por una sola serie. El albedo de verano
de Landsat, 1985–2025, sube en El Ejido (invernaderos; p < 0,001) y no en Tabernas (p = 0,82), y la prueba regional de los
dos dice p = 0,0009: una tendencia que Tabernas no tiene. Por eso cada prueba lleva la **prueba de homogeneidad** de
[van Belle y Hughes (1984)](https://doi.org/10.1029/WR020i001p00127), cuya hipótesis nula es que las series tienen la misma
tendencia. Con Zᵢ = Sᵢ / √var(Sᵢ) de cada una de las k series (sin la corrección por continuidad, como ellos), la suma de
(Zᵢ − media de Z)² sigue una ji-cuadrado de k − 1 grados de libertad:

| Columna | Qué es |
|---|---|
| `chi2_homogeneity`, `p_homogeneity` | la prueba tal como se publicó, que supone series independientes |
| `p_homogeneity_corrected` | el mismo estadístico con la correlación de las series, estimada como en `p_corrected` ([Dietz y Killeen, 1981](https://doi.org/10.1080/01621459.1981.10477624)); vacía con menos de 3 años por serie |
| `homogeneous` | `False`, con un **aviso**, si la segunda (o la primera donde está vacía) es menor que `alpha` |

En ese ejemplo p = 0,0006 y 0,001: las regiones son distintas. Cuando lo son, lee la tendencia de cada una en su propia
fila, no la tendencia común ni su pendiente.

- **Por qué dos valores.** Las regiones vecinas comparten los años buenos y los malos, así que una diferencia entre ellas es
  más clara de lo que supone la primera prueba. En simulaciones de 2 regiones y 20 años con una correlación de 0,9, una con
  una tendencia de 2 desviaciones típicas y la otra sin ninguna, la prueba publicada encontró la diferencia en un 20 % de
  los casos y la corregida en un 97 %; sin diferencias, las dos se quedaron en un 5 % o menos.
- **Pocos años.** La aproximación normal necesita unos 10 años o más. Con menos de 3 años por serie las correlaciones se
  estiman mal (la prueba corregida no veía diferencias claras), y decide la publicada, que ve poco cuando las series van
  juntas: con 12 meses de 24 años, una correlación de 0,6 y una tendencia de 2 desviaciones típicas en un solo mes,
  encontró la diferencia en un 5 % de los casos (con 36 años, la corregida en un 70 %). Así que con 12 meses y menos de 36
  años, `homogeneous` = `True` dice poco: mira la tendencia de cada mes.
- **Años correlacionados.** Como Mann-Kendall, supone que cada año es independiente del anterior. Con una autocorrelación de
  0,3 encuentra diferencias falsas en un 10–20 % de los casos, aproximadamente, y con 0,6 en un 25–50 % con 2 a 4 series y
  en torno al 80 % con 12 (de 25 a 40 años).
- **Compara lo constantes que son las tendencias (Z), no sus pendientes.** Con la misma pendiente, una región con menos años
  o más ruido tiene una Z menor: con pocas regiones, lee su [diferencia de cada año](#un-lugar-y-su-control). `True` tampoco demuestra que sean iguales: con pocos años puede no ver la diferencia.
- Que una región sea significativa y otra no, no demuestra por sí solo que sean distintas
  ([Gelman y Stern, 2006](https://doi.org/10.1198/000313006X152649)): para eso está esta prueba.

**Años que dependen del anterior.** `p_corrected` tiene en cuenta la correlación entre las series, no la de un año con el
siguiente. `p_ar1` añade la segunda: la z de `p_corrected` dividida por √(n/n\*) de MK-AR1, con la media de φ (`phi`) y de los
años de las series. Es una aproximación nuestra, y un **aviso** dice si la tendencia común deja de ser significativa con ella.

Comprobado con pyMannKendall 1.4.3 (`seasonal_test` y la varianza de `correlated_seasonal_test`, que no aplica la
corrección por continuidad). Cada serie usa siempre la prueba de Mann-Kendall, sea cual sea `test`. Aún no está en los mapas de
tendencia, el plugin de QGIS ni la app de Earth Engine.

### Tasa de falsos descubrimientos de los mapas de tendencia

Un mapa de tendencia hace una prueba en cada píxel: con `alpha` = 0,05, alrededor de un 5 % de los píxeles **sin**
tendencia salen significativos, y una región tiene miles de píxeles, así que un mapa de píxeles «significativos» puede
tener muchos falsos. La opción `fdr` (apagada por defecto; `--fdr` en la línea de comandos, **o los significativos con FDR q =**
en el plugin de QGIS y **o los significativos con una tasa de falsos descubrimientos q =** en la app de Earth Engine) deja en cambio los píxeles
significativos con la **tasa de falsos descubrimientos** q del procedimiento de Benjamini y Hochberg (1995): de los
píxeles que quedan, se espera que como mucho una fracción q sean falsos descubrimientos.

1. Se ordenan los m p-valores de los píxeles de la región con tendencia: p(1) ≤ p(2) ≤ … ≤ p(m).
2. El umbral es p\* = el mayor p(i) con p(i) ≤ (i / m) · q.
3. Son significativos los píxeles con p ≤ p\* (ninguno si ningún p(i) lo cumple).

Earth Engine no ordena millones de píxeles: da un **histograma de log10 p** de la región (1200 intervalos de 10⁻¹² a 1,
100 por década, de un 2,3 % de p de ancho cada uno; más finos cerca de 0, donde está p\*), y p\* es el borde superior e
del último intervalo cuyo número de p-valores hasta él, C, cumple e ≤ (C / m) · q. Ese p\* es el del procedimiento o
algo menor: nunca más píxeles significativos que el procedimiento exacto (con p-valores simulados, a menos de un 1 % de
ellos). El mapa es entonces la tendencia con solo los píxeles con p ≤ p\*. En `download_trend`, los p-valores son los de
los píxeles de la malla del GeoTIFF (su resolución); en `trend_map` y la app de Earth Engine, los de todos los píxeles
de los datos o, en una región con más de 250 000, los de los píxeles bajo 20 000 puntos aleatorios (`sampled` en el
resultado; `m` cuenta los puntos con valor), lo que mantiene rápido el mapa, pues Earth Engine calcula la tendencia solo
alrededor de los puntos. Cada uno es el p-valor de un píxel de los datos (a su escala, `scale`): nunca el de un píxel
más grande, que Earth Engine calcularía con las imágenes promediadas en él, ni una media de p-valores. Con puntos
aleatorios, p\* es una estimación del de todos los píxeles (las proporciones de p-valores de 20 000 puntos son las de
la región con un error de menos de medio punto porcentual); el GeoTIFF de `download_trend` (y el plugin de
QGIS) usa todos los píxeles de su malla.

El resultado lo dice: `fdr` = {`q`, `p_star`, `m` (píxeles con tendencia), `significant` (píxeles que quedan), `scale`}, también
en el nombre de la capa, los metadatos del GeoTIFF (`monitoreo`) y el README de los resultados, p. ej. *FDR q = 0.1
(Benjamini-Hochberg): p <= 0.0031, 1520 of 48210 pixels of 30 m*. `fdr` y `alpha` son dos umbrales de los mismos p-valores: da
uno de los dos.

- **Autocorrelación espacial**: los píxeles vecinos tienen valores parecidos, así que sus pruebas no son
  independientes. Con esa dependencia positiva el procedimiento sigue siendo válido, o algo conservador, y Wilks (2016)
  recomienda **q = 2·alfa** (p. ej. q = 0,1 para alfa = 0,05) para no perder potencia.
- La prueba de cada píxel es la de `test`: si los años dependen unos de otros, `mk-ar1` da de partida mejores valores p
  (Hamed-Rao y TFPW, no: dan más tendencias falsas).
- La tasa es la de los píxeles de la región: un mismo píxel puede ser significativo en una región pequeña y no en una
  grande (o al revés), porque cambian m y la fracción de píxeles con tendencia.

#### Cuando ningún píxel es significativo

Con pocos años o un q (o `alpha`) pequeño, a menudo no pasa ningún píxel. El mapa sale entonces vacío: su leyenda dice
**No significant pixel** en vez de una rampa de colores, y un aviso da el umbral más pequeño que dejaría algún píxel,
también en `none_significant` del resultado: `min_q` con `fdr` (el menor (m / i) · p(i), del mismo histograma,
redondeado hacia arriba) o `min_p` con `alpha` (el menor p-valor). Por ejemplo, el NDVI de MODIS en el Parque Nacional
de Doñana de 2014 a 2023 (6373 píxeles de 250 m) no tiene ningún píxel significativo con q = 0,001, y el q más pequeño
que deja alguno es 0,825: se esperaría que hasta el 82,5 % de los píxeles que quedaran fueran falsos.

Ese número dice lo lejos que están los datos del umbral. **No es un umbral para usar**: q (o alfa) se elige antes de
ver el mapa, y uno elegido para que el mapa no salga vacío ya no controla sus píxeles falsos. Un mapa vacío tampoco
demuestra que no haya tendencia: con 10 años, la prueba solo encuentra las fuertes.

#### Cuándo usar el FDR: un ejemplo

Ejemplo: tendencia del NDVI en Sierra Nevada 2001-2024 con MODIS a 250 m: unos 27 000 píxeles, un test de
Mann-Kendall en cada uno.

- **Sin FDR** (alfa = 0,05): aunque nada cambiara, ~5 % de los píxeles (~1350) saldrían significativos por azar,
  agrupados en manchas por la autocorrelación espacial. Un «X % de la sierra reverdece» estaría inflado.
- **Con FDR** q = 0,1 (Benjamini-Hochberg): de los píxeles marcados, como mucho un 10 % en promedio son falsos
  positivos.

Qué umbral de p resulta: **p\* ≤ q · R / m** (aproximadamente igual; R = píxeles marcados, m = total). Con q = 0,1 y
m = 27 000, los valores de la tabla son cotas superiores de p\*:

| Píxeles con tendencia | p\* (cota superior) |
| --- | --- |
| sin señal | ≈ 0,1 / 27 000 ≈ 0,000004 (casi como Bonferroni) |
| 10 % | ≈ 0,01 |
| 50 % | ≈ 0,05 |
| más del 50 % (cambio generalizado) | > 0,05: más permisivo que alfa = 0,05, y es correcto |

q no es un umbral de p: el FDR es exigente con poca señal y se relaja con mucha. Por eso Wilks (2016) recomienda
q = 2·alfa. MonitorEO muestra p\* en el resultado.

- **Cuándo usarlo**: cuando el resultado es el mapa (dónde hay tendencia, qué superficie cambia), al comparar
  proporciones de píxeles con tendencia entre zonas y en mapas de significancia que se publican.
- **Cuándo no hace falta**: una sola serie regional (un único test), un píxel o parcela elegidos de antemano, o la
  exploración sin afirmar significancia.
- **Cautela**: el FDR no corrige la autocorrelación temporal de cada serie; con residuos autocorrelacionados usar
  también MK-AR1 ([más arriba](#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw); Hamed y Rao 1998,
  [doi:10.1016/S0022-1694(97)00125-X](https://doi.org/10.1016/S0022-1694(97)00125-X)).
- **Mapa interactivo**: en regiones de más de 250 000 píxeles p\* se estima con 20 000 puntos aleatorios; si los
  píxeles significativos son muy pocos (< 0,5 %) el umbral es inestable: para conclusiones, usar el GeoTIFF de
  `download_trend`, que aplica BH a todos los píxeles.
- **Un mapa de z con FDR** (una comparación de periodos en anomalías estandarizadas): el resultado dice además la |z|
  que necesita un píxel para pasar p\* (`z_star`, con los años de la referencia y del otro periodo: la t\* de Student
  con n − 1 grados de libertad × √(1/k + 1/n); un píxel con menos años necesita más). Con pocos años y muchos píxeles es
  alta: en Picos de Europa (MODIS 250 m, primavera de 2017 frente a 2003–2016, 11 570 píxeles) q = 0,1 pidió |z| ≥ 4,7
  y dejó 73 píxeles, y q = 0,2 (2·alfa, con alfa = 0,1) |z| ≥ 3,8 y 179, cuando 761 píxeles tenían z ≤ −2 (y 149 z ≥ 2). Ese mapa es el núcleo
  donde el cambio es seguro (y, con tan pocos años, solo donde es grande), no su extensión: para la extensión, el mapa de z sin FDR, su distribución o una
  zona de control.

Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: a practical and powerful approach to
multiple testing. *Journal of the Royal Statistical Society: Series B (Methodological)*, 57(1), 289–300.
[doi:10.1111/j.2517-6161.1995.tb02031.x](https://doi.org/10.1111/j.2517-6161.1995.tb02031.x) ·
Wilks, D. S. (2016). "The stippling shows statistically significant grid points": how research results are routinely
overstated and overinterpreted, and what to do about it. *Bulletin of the American Meteorological Society*, 97(12),
2263–2273. [doi:10.1175/BAMS-D-15-00267.1](https://doi.org/10.1175/BAMS-D-15-00267.1)

## Comparación de dos periodos

Un **periodo de referencia** (`start` a `end`) y **otro** (`other_start` a `other_end`).

- **En tabla y gráfica** (`compare_series`): la media de cada parte del año (`step`: meses, 16 días o el año)
  sobre los años de cada periodo, y su diferencia (otro − referencia). La tabla y el CSV tienen también la **desviación
  típica entre años** de cada periodo (`std_reference` y `std_other`: la muestral, con n − 1; vacía con un solo año con
  datos) sus años con datos (`n_reference` y `n_other`) y la cobertura media de esos años (`coverage_reference` y
  `coverage_other`, de 0 a 1). Con `step='annual'` la gráfica dibuja el **valor de cada año**
  como un punto del color de su periodo y la media de cada periodo como una línea (un panel por región), para ver si la
  diferencia sale de lo que varían los años. Es una descripción, no una prueba: con pocos años, la desviación típica es
  muy incierta, y los años seguidos no suelen ser independientes. Los polígonos con el mismo nombre se numeran desde el
  segundo («parcela (2)»).
- **En mapa** (`compare_map`, `download_comparison`): la variable agregada en el tiempo (como en los mapas) en
  cada periodo y su diferencia; el GeoTIFF tiene las bandas `difference`, `reference` y `other`.

- **En anomalías estandarizadas** (`z=True` en `compare_map` y `download_comparison`; la casilla **En anomalías
  estandarizadas (z)** de la app): la métrica de cada año del otro periodo (en su temporada), su media, menos la media
  de las de los años del periodo de referencia (al menos 3), dividida por su desviación típica entre años: z = −2 es
  dos desviaciones típicas por debajo de lo habitual en los años de referencia. El GeoTIFF tiene las bandas `z`,
  `difference`, `reference`, `reference_std`, `other` y `p_value`.
- **Con FDR** (`fdr=0.05` junto a `z=True`; `--fdr 0.05` en la línea de órdenes; la casilla **Only the pixels significant at a
  false discovery rate q =** junto a la de z en QGIS y en la app): solo se quedan los píxeles cuya diferencia es significativa con la tasa de falsos descubrimientos
  de Benjamini-Hochberg (ver [Tasa de falsos descubrimientos](#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia)). La `p_value` de cada píxel es la de una
  prueba t de Student de la media del otro periodo frente a la de la referencia: t = diferencia / (desviación típica ×
  √(1/k + 1/n)), con n − 1 grados de libertad (n: los años de la referencia; k: los del otro periodo). Con pocos años
  de referencia (p. ej., 3, 2 grados de libertad), solo diferencias muy grandes resultan significativas.
- **Sin la tendencia de la referencia** (`detrend=True` junto a `z=True`; `--detrend` en la línea de órdenes; la
  casilla **Quitar la tendencia de los años de referencia** de la app y **against the line of the reference years** de
  QGIS; desactivado por defecto): cuando los años de referencia ya tienen una tendencia (un reverdecimiento que sigue, un
  declive lento), su media no es lo que el otro periodo habría sido sin un cambio, y el mapa de z mezcla esa tendencia
  con el cambio. Con `detrend`, cada píxel ajusta la recta de mínimos cuadrados de los valores de sus años de referencia
  (al menos 4) y el otro periodo se compara con la **predicción de esa recta para su año medio**: `reference` es esa
  predicción, `reference_std` la desviación típica residual alrededor de la recta, z = (otro − predicción) / desviación
  residual, y `p_value` es la de la t de Student de una predicción, t = diferencia / (desviación residual × √(1/k + 1/n
  + (t̄ₒ − t̄)² / Sxx)), con n − 2 grados de libertad (t̄ₒ y t̄ los años medios del otro periodo y de la referencia, Sxx
  la suma de los cuadrados de los años de referencia alrededor de su media; Draper y Smith, 1998,
  [doi:10.1002/9781118625590](https://doi.org/10.1002/9781118625590)). Lee sus
  [limitaciones](#limitaciones-del-mapa-sin-la-tendencia) antes de usarlo.

### Limitaciones del mapa sin la tendencia

`detrend` responde a otra pregunta que el mapa con la media: no «¿es el otro periodo inusual para los años de
referencia?», sino «¿se sale de la recta que seguían esos años?». Esa respuesta descansa en supuestos que los datos rara
vez prueban, así que está desactivado por defecto y conviene leerlo junto al mapa de z con la media.

- **La recta se extrapola.** La predicción lleva la tendencia de la referencia más allá de su último año. Cuanto más
  lejos el otro periodo, mayor (t̄ₒ − t̄)² / Sxx y menos segura la predicción; y nada dice que la tendencia siguiera:
  un reverdecimiento que se paró, o un declive que se estabilizó, se lee como un cambio en el otro periodo.
- **Una recta es un modelo.** Un ciclo (años húmedos y secos alternos), una ruptura (un incendio o un cambio de gestión
  dentro de la referencia) o una curva (una recuperación que se frena) no son rectas: sus residuos no son ruido, la
  desviación residual sale demasiado grande o demasiado pequeña, y la z es errónea. Mira la
  [tendencia](#tendencias-estacionales-mann-kendall-y-sen) y la serie temporal (`time_series`) de la referencia antes
  de fiarte de la recta.
- **Cuesta potencia.** La recta gasta dos grados de libertad (n − 2 en vez de n − 1) y su predicción añade su propia
  incertidumbre, así que solo cambios mayores resultan significativos. En una ejecución en Picos de Europa (NDVI de
  MODIS a 250 m, del 9 de mayo al 25 de junio, 2017 frente a 2003-2016), el mapa con la media conservó 73 píxeles con
  FDR q = 0,1, y el mapa sin la tendencia ninguno.
- **La misma |z| significa menos.** z divide solo por la desviación residual, que es menor que la desviación entre
  años, mientras que la p cuenta también la incertidumbre de la recta. Por eso un mapa sin la tendencia tiene más
  píxeles con |z| ≥ 2 aunque no haya ningún cambio: compara los dos mapas por sus p, o por la |z| que pide el FDR
  (`z_star`), no por cuántos píxeles pasan una |z|.
- **Necesita más años.** Al menos 4 años de referencia con valor en el píxel (2 grados de libertad), y una recta de 4
  o 5 años es frágil: un año raro la inclina. Lo mejor son 10 años o más.
- **Solo años nuevos.** El otro periodo no debe solaparse con la referencia (las herramientas lo rechazan): la p es
  la de años fuera de la recta, no dentro de ella.
- **Años independientes.** La prueba toma los años como independientes y normales alrededor de la recta, sin
  corrección por autocorrelación (como la de [MK-AR1](#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw) en los mapas de
  tendencia): con años correlacionados las p salen demasiado pequeñas.
- **Temporadas que cruzan el año nuevo.** Cada temporada cuenta en el año en que empieza, y un periodo que empieza o
  acaba dentro de una temporada se queda con parte de ella: los años medios se mueven y con ellos la predicción. Con
  una temporada como `11-01` a `03-31`, empieza y acaba los dos periodos con temporadas enteras.
- **Las bandas cambian de significado.** En el GeoTIFF, `reference` es la predicción de la recta para el otro periodo
  (no la media de los años de referencia) y `reference_std` la desviación residual; el README del archivo y el visor
  lo dicen.

## Anomalías estandarizadas

`anomalies` (`monitoreo anomalies`, `mo_anomalies()`, el servidor MCP y el asistente) da la **z de cada paso** de una
serie temporal (`step` diario, mensual, de 16 días o anual): su valor menos la media de la misma parte del año (ese mes, esos
16 días; el año) en los años del periodo de referencia (`reference`, por defecto todo el periodo; una que
empieza antes de `start`, como el estudio de 2021 a 2025 frente a 2017 a 2020, hace que la serie empiece con ella, y un aviso
lo dice si eso añade pasos; no puede acabar después de `end`), dividido por su desviación típica (muestral). Una parte del año necesita al menos `min_years` (3) valores en
la referencia; con menos, o sin variación entre ellos, no tiene z. Un paso diario (p. ej., una ola de calor) se compara
con los días de los años de referencia a menos de 7 días de la misma fecha, porque un día al año es poco y a menudo
está nublado.

También da los **episodios**: rachas de pasos consecutivos con |z| ≥ `threshold` (1,5) del mismo signo, con su primer y
último paso, su número de pasos, su pico (la z más extrema), su intensidad (la suma de sus z) y su z media. Un paso sin
z termina un episodio. Se escriben en un CSV de los pasos y otro de los episodios, con un gráfico de las z.

```python
# Los veranos de 2001-2024 de la Sierra de las Nieves frente a los de 2001-2015
mo.anomalies({'wdpa_id': 555700945}, 'NDVI', 'Modis', '2001-01-01', '2024-12-31', step='annual',
             season=['06-01', '09-30'], reference=['2001-01-01', '2015-12-31'], csv='anomalias.csv')
```

La referencia también se puede dar en años: `reference=[2001, 2015]` va del 1 de enero de 2001 al 31 de diciembre de 2015.

La z dice lo inusual que es un paso frente a la variación de los años de referencia, no si el cambio es duradero (para
eso, las [tendencias](#tendencias-estacionales-mann-kendall-y-sen) o la [recuperación](#recuperación-tras-una-perturbación)).

**Cuán inusual es una z: `p_value`.** La media y la desviación típica de la referencia son estimaciones de n valores, y
con pocos años fallan mucho. Sin ningún cambio (valores independientes y normales), la z de un paso fuera de la
referencia es √(1 + 1/n) veces una t de Student con n − 1 grados de libertad: |z| ≥ 1,5 sale en el 32 % de los pasos
con 3 años de referencia, en el 19 % con 10 y en el 13 % con muchos (la distribución normal). Por eso cada paso tiene
también `p_value`, la probabilidad bilateral de un valor tan alejado de la media sin ningún cambio, con esa t
predictiva: (valor − media) / (sd·√(1 + 1/n)). Un paso dentro de la referencia forma parte de su propia media y
desviación típica, así que su |z| no puede pasar de (n − 1)/√n (1,15 con 3 años: nunca llega al umbral de 1,5); su
`p_value` lo deja fuera de la referencia (n − 1 valores, n − 2 grados de libertad). `in_reference` dice si el paso está
dentro de la referencia, y `coverage`, la parte de la región con datos: las barras de los pasos con menos de la mitad,
o que nombra un aviso, son huecas. Un paso diario no tiene `p_value`: sus días de referencia mezclan días del mismo año y de años
distintos, que no son independientes.

El resumen de cada región da `reference_n_min` (los valores de referencia de la parte del año que menos tiene),
`steps_in_reference` y `false_alarm`, la proporción esperada de pasos fuera de la referencia con |z| ≥ `threshold`
sin ningún cambio con esos valores. Las herramientas **avisan** cuando la referencia tiene menos de 10 años y cuando
todos los pasos están dentro de ella (la referencia por defecto es todo el periodo) o la cota de su z queda por debajo
del umbral. Lo mejor es una referencia anterior a los años que se estudian, de 10 años o más.

**Dónde fue un episodio.** La z de la serie es la de la región (su estadístico espacial); el mapa de la anomalía
estandarizada de cada píxel de un episodio es una [comparación de periodos](#comparación-de-dos-periodos) con `z`: los días
del año del episodio (del primer día de su primer paso al último día del último; en una serie anual, su temporada) en
sus años, frente a esos mismos días en los años de referencia. `anomalies` da los argumentos de ese mapa para cada
episodio (`episode_maps`: `start` y `end` de la referencia, `other_start`, `other_end`, `season`, `metric` y `z`), para
`compare_map` o `download_comparison` con la misma región, variable y filtros; un episodio que cruza el año nuevo no
lo tiene (sus días no son los de un año: el mapa de cada año), ni una referencia de menos de 3 años (la z los
necesita). En una serie anual con una temporada que cruza el año nuevo (p. ej., `11-01` a `03-31`), el mapa toma las
temporadas enteras del episodio y las que empiezan dentro de la referencia: con octubre a mayo y la referencia
`2000-10-01` a `2020-09-30`, las 20 temporadas de 2000-01 a 2019-20 (hasta el 31 de mayo de 2020). Si la serie empieza dentro de una temporada, su z cuenta esa temporada cortada, pero el mapa la deja fuera de la referencia. El mapa de un episodio diario compara sus días con esos mismos días
de los años de referencia, no con los 15 días de alrededor como su z: con nubes, muchos píxeles pueden quedar sin
valor. La línea de comandos escribe la orden completa del episodio negativo más fuerte y la del positivo más
fuerte (los de mayor intensidad, que cuenta cuánto duraron, no los de mayor pico: si otro episodio de ese signo tiene un
paso más extremo, dice cuál), para que un episodio húmedo largo no esconda una sequía; el
complemento de QGIS añade al mapa el del episodio elegido en la ventana de las anomalías (**Map of**) y la app de Earth
Engine tiene **Map of the episode** bajo la tabla de los episodios.

```python
res = mo.anomalies(region, 'NDVI', 'Modis', '2010-01-01', '2024-12-31', reference=['2010-01-01', '2019-12-31'])
m = max((e for e in res['episode_maps'] if e['map']), key=lambda e: e['start'])['map']
mo.download_comparison(region, 'NDVI', 'Modis', path='episodio.tif', **m)
```
## Severidad de incendios (dNBR)

La severidad de un incendio se mide con el **dNBR**: el NBR de un periodo antes del fuego menos el de un periodo
después (cada uno, la mediana de sus imágenes con los filtros por píxel; el agua, la permanente del JRC Global
Surface Water y no la marcada en cada imagen, que confunde lo quemado con agua: ver
[Filtros por píxel](#filtros-por-píxel)), clasificado con la escala del USGS (Key y
Benson, 2006), como la [práctica recomendada de UN-SPIDER](https://un-spider.org/advisory-support/recommended-practices/recommended-practice-burn-severity/burn-severity-earth-engine),
y se pinta con los colores de esa práctica en los mapas, leyendas y gráficas de todas las herramientas (que dan los
nombres de las clases en inglés):

| Clase | En las herramientas | dNBR | Color |
|---|---|---|---|
| Rebrote alto | Enhanced regrowth, high | < −0,25 | `#7a8737` |
| Rebrote bajo | Enhanced regrowth, low | −0,25 a −0,1 | `#acbe4d` |
| No quemado | Unburned | −0,1 a 0,1 | `#0ae042` |
| Severidad baja | Low severity | 0,1 a 0,27 | `#fff70b` |
| Severidad moderada-baja | Moderate-low severity | 0,27 a 0,44 | `#ffaf38` |
| Severidad moderada-alta | Moderate-high severity | 0,44 a 0,66 | `#ff641b` |
| Severidad alta | High severity | ≥ 0,66 | `#a41fd6` |

`burn_severity` da las hectáreas de cada clase en cada polígono y un GeoTIFF con las bandas `dnbr`, `severity` (clase
−2 a 4), `nbr_before` y `nbr_after`. Conviene que los dos periodos sean de la misma época del año o cercanos al
incendio: entre estaciones distintas, el cambio estacional de la vegetación se confunde con el del fuego.

**Hectáreas sin datos.** Un píxel solo tiene severidad si tiene datos en los dos periodos. La tabla de las clases y las
estadísticas del RBR y del RdNBR dan las hectáreas que no los tienen (`no_data_ha`) y su porcentaje de la región
(`no_data_percent`), los mismos en todas las filas de la región, y desde el 5 % un aviso. Las hectáreas de las clases y la
superficie quemada son solo las del resto: pudo arder más. Pasa si los filtros quitaron todas las imágenes (nubes, nieve), si
no hay imágenes o con Landsat 7, cuyas imágenes tienen bandas sin datos desde el 31 de mayo de 2003. Por ejemplo, en el
incendio de Garajonay de 2012 (EFFIS 8639), con Landsat 7 y los veranos de 2011 y 2013, hay severidad en 1.463,6 ha y faltan
842,1 (el 36,5 %). Las que faltan no son cero ni se pueden repartir entre las clases sin suponer que arden como el resto. Con una
condición (`where`), el porcentaje es el de los píxeles que la cumplen; el agua que quita el filtro de agua también cuenta como
sin datos. Prueba periodos más largos, otro sensor o menos filtros.

Además del dNBR (`index="dNBR"`, el de por defecto), `burn_severity` calcula otros dos índices: el
[RBR](#rbr-relativized-burn-ratio), continuo, y el [RdNBR](#rdnbr-dnbr-relativo-miller-y-thode-2007), el dNBR relativo
de Miller y Thode (2007), con sus propias clases y también con MODIS.

### El NBR de Sentinel-2: B8A y B12

El NBR de Sentinel-2 de los tres índices (dNBR, RBR y RdNBR, y la variable `NBR`) es el de **B8A** (infrarrojo cercano
estrecho, 865 nm, 20 m) y **B12** (infrarrojo de onda corta, 2190 nm, 20 m); en Landsat, NIR y SWIR2.

- **Por qué B8A**: el NBR se definió con el infrarrojo cercano ancho de Landsat TM, su banda 4
  ([García y Caselles, 1991](https://doi.org/10.1080/10106049109354290); Key y Benson, 2006), y las dos bandas de
  infrarrojo cercano de Sentinel-2 se le aproximan. B8A es estrecha como el infrarrojo cercano de Landsat OLI (banda 5,
  865 nm, la del NBR de Landsat 8 y 9 en MonitorEO) y tiene el píxel de B12 (20 m), mientras que B8 (842 nm) es ancha y
  de 10 m. Con el mismo NIR en los tres índices, el RBR (dNBR / (NBR antes + 1,001),
  [Parks et al., 2014](https://doi.org/10.3390/rs6031827)) es coherente con el dNBR que divide.
- **Valores de versiones anteriores**: hasta MonitorEO v0.3.127 el NBR, el dNBR y el RdNBR de Sentinel-2 usaban B8 (el
  RBR ya usaba B8A). **Sus valores cambian y no son comparables** con los de versiones anteriores: recalcula un
  incendio calculado antes con Sentinel-2 para compararlo con uno nuevo. Landsat y MODIS no cambian.
- **Las clases no cambian**: los umbrales del USGS (Key y Benson, 2006) para el dNBR y de Miller y Thode (2007) para el
  RdNBR son los mismos; se calibraron con Landsat TM, y los dos NIR de Sentinel-2 son aproximaciones a él.

### RBR (Relativized Burn Ratio)

Como alternativa al dNBR, `burn_severity` con `index="RBR"` (**Index** > **RBR** en la app de Earth Engine y en el
plugin de QGIS, y `--index RBR` en la línea de comandos) da el
**RBR** de Parks et al. (2014) tal y como lo calculan
[Silva-Cardoza et al. (2022)](https://doi.org/10.3390/rs14133122), que lo encontraron el índice que mejor se
corresponde con la severidad medida en campo:

RBR = dNBR / (NBR antes + 1,001)

- El NBR es el de las bandas **B8A y B12** de Sentinel-2 (20 m; su NBR5n), y el NIR y el SWIR2 en Landsat. Está en el
  catálogo como la variable `RBR` (Sentinel-2 y Landsat), pero compara dos periodos, así que solo `burn_severity` la
  calcula: las series, mapas y tendencias de un periodo la rechazan.
- Va **sin corrección fenológica** y **en la escala del dNBR de MonitorEO**: el artículo multiplica dNBR y RBR por 1000
  (un RBR de 0,478 aquí es 478 allí).
- Es un índice **continuo, sin clases** (no hay aún una paleta ni unos umbrales para él): da su media, mediana,
  desviación típica (`std`), coeficiente de variación (`cv`, en %), percentiles 10 y 90, mínimo y máximo y las
  hectáreas con datos en cada polígono, y un GeoTIFF con las bandas `rbr`,
  `dnbr`, `nbr_before` y `nbr_after`. La mediana y los percentiles salen de un histograma de Earth Engine de 65 536
  intervalos: a menos de unas 0,001 de los de los píxeles, aunque haya unos pocos valores extremos (con el histograma
  por defecto de Earth Engine, el percentil 10 y la mediana del entorno sin quemar de un incendio, con unos pocos
  valores atípicos, salían iguales).
- El artículo obtuvo los mejores resultados con compuestos del mínimo de un mes antes y otro después del incendio
  (`metric="min"`); MonitorEO usa la mediana por defecto, como para el dNBR.

### RdNBR (dNBR relativo, Miller y Thode 2007)

Como alternativa al dNBR, `burn_severity` con `index="RdNBR"` (**Index** > **RdNBR** en la app de Earth Engine y en el
plugin de QGIS, y `--index RdNBR` en la línea de comandos) da el **RdNBR** de
[Miller y Thode (2007)](https://doi.org/10.1016/j.rse.2006.12.006), el dNBR relativo a la vegetación que había antes
del incendio, **con las clases de severidad del artículo** (qué mide, sus clases y sus colores:
[RdNBR: dNBR relativo](#rdnbr-dnbr-relativo-incendios)):

RdNBR = dNBR / √|NBR antes|, con |NBR antes| de al menos 0,001

- **Sensores**: `Sentinel-2` (B8A y B12, 20 m, desde 2017), `Landsat` (NIR y SWIR2, 30 m, desde 1984) y `Modis` (bandas
  2 y 7 de la reflectancia diaria, 500 m): Terra (`MODIS/061/MOD09GA`, desde 2000), la de por defecto, o Aqua con
  `collection="MODIS/061/MYD09GA"` (desde julio de 2002). MODIS solo está con el RdNBR (el dNBR y el RBR lo
  rechazan), y `collection` solo vale para el RdNBR de MODIS.
- **Qué da**, en cada polígono: las **hectáreas de cada clase** (`classes`: `region`, `class` de 0 a 3, `label`,
  `rdnbr_min`, `rdnbr_max` y `ha`), la **superficie que cambió** (*changed area*, `burned_ha`: las hectáreas con
  RdNBR ≥ 0,069, de las clases de severidad baja a alta; la de sin cambio puede tener zonas que ardieron con muy poca
  severidad) y las **estadísticas del RdNBR** (`stats`: media, mediana, desviación típica, coeficiente de variación
  en %, percentiles 10 y 90, mínimo, máximo y hectáreas con datos; la mediana y los percentiles, como los del RBR, a menos de unas 0,001 de los de los píxeles).
  El CSV es la tabla de las clases, y el GeoTIFF tiene las bandas `rdnbr`, `severity` (clase 0 a 3), `dnbr`,
  `nbr_before` y `nbr_after`. Los mapas dibujan la banda `severity` con los colores de las clases, con
  su nombre y su RdNBR en la leyenda (*Low severity (RdNBR 0.069 to 0.316)*).
- **El periodo después, un año después del incendio, en la misma época que el de antes** (la evaluación extendida con
  la que se calibraron las clases): para el incendio de agosto de 2023 del Teide, antes del 15-5-2023 al 14-8-2023 y
  después del 15-5-2024 al 14-8-2024.
- Como el dNBR y el RBR de MonitorEO, va **sin el offset** del artículo (el dNBR de una zona sin quemar de fuera del
  incendio) salvo que lo dé una [región de offset](#offset-del-dnbr), y **en la escala del dNBR**: el artículo multiplica el NBR por 1000 (un RdNBR de 0,641 aquí es
  641 allí).
- Con **MODIS** (500 m), las clases son **aproximadas**: los píxeles mezclan tierra quemada y sin quemar, su RdNBR es
  menos extremo y los incendios pequeños se pierden.

### Offset del dNBR

Entre el periodo antes y el periodo después de un incendio el terreno cambia también donde no ardió: los pastos y el
brezal se secan en verano, una sequía baja el NBR, la fenología avanza. Ese cambio cuenta como dNBR, y en pastos o
brezales puede pasar el umbral de severidad baja. Con una **región de offset** (`offset_region` en Python, R y el
servidor MCP, `--offset-region` en la línea de comandos, **Offset region** en el plugin de QGIS, una capa de
polígonos, y **Usar esta región como región de desplazamiento** en la app de Earth Engine, con esa región elegida antes), una región de **terreno sin quemar cerca del incendio, de la misma
vegetación** (p. ej. un anillo alrededor sin el incendio), la mediana del dNBR de sus píxeles se resta del dNBR **antes
de sus clases, el RBR y el RdNBR**, como el offset de [Miller y Thode (2007)](https://doi.org/10.1016/j.rse.2006.12.006)
y [Parks et al. (2014)](https://doi.org/10.3390/rs6031827):

dNBR − offset · (dNBR − offset) / (NBR antes + 1,001) · (dNBR − offset) / √|NBR antes|

La respuesta da el offset (`offset`), y la banda `dnbr` del GeoTIFF es el dNBR sin él. En el incendio de Lanjarón de
septiembre de 2005 (Landsat 5), un anillo de terreno sin quemar a su alrededor da un offset de 0,027; el RdNBR de ese
anillo tiene entonces una mediana de unos 0.

### Perímetro de la superficie quemada

Con la severidad de un incendio (dNBR, RBR o RdNBR), `burn_severity` puede dar también el **perímetro de la superficie
quemada como polígonos**, para descargarlo o para usarlo como **área de estudio de otros análisis**: por ejemplo, la
serie del NDVI de los años después del incendio solo dentro de lo que ardió. Se pide con `perimeter` (el fichero que
escribir) en Python y R, `--perimeter` en la línea de comandos, `perimeter: true` en el servidor MCP y el asistente,
la casilla **Perimeter** en el plugin de QGIS y **Compute the perimeter** en la app de Earth Engine.

- **Qué píxeles están quemados**: los de un índice de al menos `burned_min`. Por defecto, el valor desde el que sus
  clases dicen quemado: **dNBR ≥ 0,1** (severidad baja y más, USGS) o **RdNBR ≥ 0,069** (con cambio, Miller y Thode
  2007). El **RBR no tiene clases**: hay que dar el valor (p. ej. 0,1). Se puede dar otro valor con cualquier índice,
  p. ej. dNBR 0,27 para el perímetro de la severidad moderada y alta.
- **Parches e islas**: los píxeles quemados que se tocan, aunque sea por una esquina, forman un parche. Se quitan los
  **parches de menos de `min_ha`** (1 ha por defecto: píxeles sueltos de cosechas o nubes que quedaron) y se rellenan
  las **islas sin quemar de menos de `min_ha`** dentro de ellos; las islas más grandes quedan como huecos. Con
  `min_ha=0`, todos los píxeles y todas las islas.
- **Qué da**: un fichero de polígonos (`.gpkg`, `.geojson` o `.shp`; en la app, GeoJSON o KML) en EPSG:4326, con un
  **MultiPolygon por cada polígono de la región** y sus campos `region`, `ha` (su superficie, calculada sobre la malla
  de los píxeles), `patches` (sus parches), `index`, `burned_min`, `min_ha`, `sensor`, `before` y `after`; y, en la
  respuesta, `perimeter`, `perimeter_ha` y `perimeter_patches`. Su README explica cada campo, con su unidad en UDUNITS.
- **Solo el incendio** (`seed` o `largest`; `--seed LON LAT` o `--largest`; **Keep** en el plugin de QGIS, **Parches**
  en la app de Earth Engine): en una región grande (un parque, un municipio) otras manchas pasan también el umbral: otros
  incendios, cortas, pastos que se secaron. Con un punto en el incendio (`seed=[lon, lat]`) el perímetro se queda solo
  con la mancha que lo contiene (o la más cercana); con `largest`, solo con la mayor; la respuesta dice cuál
  (`perimeter_kept`). Las hectáreas de las clases siguen siendo las de toda la región: da el perímetro como región de
  otra severidad para las del incendio solo. En una caja de 24 × 20 km alrededor del incendio de Lanjarón de 2005, el
  perímetro tiene 480 manchas; la mayor, el incendio, 3.957 ha con Landsat 5 (3.381 ha oficiales).
- **Como región**: `{'file': 'perimetro.gpkg', 'name_field': 'region'}` en Python, la línea de comandos y el
  servidor MCP; `mo_sf(sf::read_sf("perimetro.gpkg"), "region")` en R; la capa del perímetro en **Region** > **Layer**
  en QGIS; **Use as the region** en la app; y, en el asistente, el área de estudio `burned_area_<n>` que crea solo.
- Es un perímetro **de la imagen**, no de campo: sigue los bordes de los píxeles (20 m con Sentinel-2, 30 m con
  Landsat, 500 m con MODIS) y los filtros de píxeles y las condiciones de **Only the pixels where** dejan huecos donde
  no hay datos (los de menos de `min_ha`, rellenos).

### Calibrar los umbrales con parcelas de campo (CBI o GeoCBI)

Los umbrales de las clases de MonitorEO son los publicados: los del USGS para el dNBR (Key y Benson, 2006) y los de
Miller y Thode (2007) para el RdNBR, calibrados con Landsat TM en bosques de coníferas de Norteamérica. En un matorral
mediterráneo, con Sentinel-2 o un año después, **no tienen por qué separar igual las clases**. Con parcelas de campo
de un incendio (o mejor, de varios) en las que se midió el **CBI** (*Composite Burn Index*, de 0 a 3; Key y Benson,
2006) o el **GeoCBI** ([De Santis y Chuvieco, 2009](https://doi.org/10.1016/j.rse.2008.10.011), que pondera cada estrato
por su fracción de cubierta), `calibrate_severity` (Python y el servidor MCP; `monitoreo calibrate-severity` en la línea
de comandos; `mo_calibrate_severity()` en R) calcula los umbrales propios:

- **El modelo**: ajusta a las parcelas la curva **índice = a + b·exp(c·CBI)**, la forma no lineal con la que Miller y
  Thode (2007) relacionaron el RdNBR con el CBI (c se busca en una rejilla de −3 a 3, y a y b por mínimos cuadrados
  para cada c), y da el valor del índice en los **límites de las clases de CBI** de Miller y Thode (2007): 0,1
  (sin cambio / baja), 1,25 (baja / moderada) y 2,25 (moderada / alta).
- **La incertidumbre**: intervalos del 95 % de cada umbral con 1000 remuestreos *bootstrap* de las parcelas, y el
  **error de predicción por validación cruzada dejando una fuera** (`loo_rmse`, *leave-one-out*) junto al del ajuste
  (`rmse`). Si `loo_rmse` es claramente mayor que `rmse`, la curva sigue a las parcelas más que al incendio
  (**sobreajuste**). Con menos de 10 parcelas no calcula; con menos de 30, o sin parcelas de alguna clase (su umbral se
  extrapola), lo avisa.
- **La sensibilidad**: con el mapa del índice (`--index-map`, p. ej. el GeoTIFF de `burn`), las hectáreas de cada
  clase con los umbrales calibrados, con los de MonitorEO y con los calibrados desplazados juntos −0,1, −0,05, 0, 0,05 y
  0,1 (en la unidad del índice): cuánto cambia la superficie de cada clase con una elección razonable de los umbrales.
- **Las escalas**: el índice, como lo da MonitorEO, sin el factor 1000 de los artículos (un RdNBR de 0,641 aquí es 641
  allí). Sin Earth Engine: lee un fichero de puntos con el índice y el CBI de cada parcela.

Precauciones: las parcelas de un solo incendio dan umbrales **de ese incendio**; para una región, parcelas de varios
incendios y validación por incendio (dejar uno fuera entero), no por parcela. El índice de cada parcela debe ser el de
su píxel (o la media de una ventana de 3 × 3 si la posición GPS tiene varios metros de error).

## Exactitud de un mapa de clases y áreas ajustadas

Contar los píxeles de cada clase de un mapa (las hectáreas de `burn`, de `areas`) da una **superficie sesgada por sus
errores**: si el mapa confunde severidad moderada con alta, las hectáreas de alta salen de más o de menos. Las
**buenas prácticas** de [Olofsson et al. (2014)](https://doi.org/10.1016/j.rse.2014.02.015) estiman la exactitud del
mapa y la superficie de cada clase sin ese sesgo, con un intervalo de confianza, a partir de una **muestra aleatoria
estratificada** por las clases del mapa, etiquetada con su clase verdadera:

1. **La muestra**: `accuracy_sample` (`monitoreo accuracy-sample MAPA.tif`, `mo_accuracy_sample()`) sortea los puntos
   al azar dentro de cada clase de un GeoTIFF de clases en un sistema de coordenadas proyectado: **50 por clase como
   mínimo** (todos los píxeles de una clase más pequeña) y el resto en proporción a su superficie (100 por clase por
   defecto; `--points` para otro total, `--seed` para repetir el sorteo). Escribe un GeoPackage de puntos en el centro de
   sus píxeles con el campo `map_class` y el campo `reference_class` vacío. Un aviso nombra las clases con menos de 50
   puntos (una clase de pocos píxeles los recibe todos, p. ej. 1 punto en una clase de 1 píxel): únela a una clase
   vecina, quítala del mapa o pide más puntos. Sus superficies (`mapped_ha`) son las de los píxeles enteros del GeoTIFF,
   el mapa que evalúa la muestra; las de `burn_severity` ponderan los píxeles del borde por la parte dentro de la
   región, así que una clase pequeña o estrecha puede diferir algún % (un 12 % en una prueba).
2. **El etiquetado**: rellena `reference_class` con la **clase verdadera** de cada punto, de campo o de imágenes de más
   resolución (ortofotos del PNOA, imágenes de muy alta resolución), **sin mirar el mapa** (para no copiar sus errores).
   Es la parte que cuesta tiempo y la que da valor al resultado.
3. **La estimación**: `adjusted_area` (`monitoreo adjusted-area MAPA.tif MUESTRA.gpkg`, `mo_adjusted_area()`) da:
   - la **matriz de error en proporciones de superficie** (p<sub>ij</sub> = W<sub>i</sub>·n<sub>ij</sub>/n<sub>i</sub>,
     con W<sub>i</sub> la fracción del mapa de la clase i);
   - la **exactitud del usuario** (de lo que el mapa dice que es la clase, cuánto lo es: el contrario de la comisión),
     la **del productor** (de lo que es la clase, cuánto recoge el mapa: el contrario de la omisión) y la **global**, cada
     una con su error típico;
   - la **superficie ajustada de cada clase** (Â<sub>j</sub> = A·Σ<sub>i</sub> p<sub>ij</sub>), con su error típico y su
     **intervalo del 95 %** (± 1,96 errores típicos), junto a la superficie contada en el mapa.

Comprobado con el ejemplo del artículo (sección 5): deforestación 21.158 ± 6.158 ha, ganancia de bosque
11.686 ± 3.756 ha, exactitud global 0,947. La muestra tiene que ser **la estratificada de ese mismo mapa** (una muestra
por conveniencia, o de otro mapa, no vale para estos estimadores), y los puntos sin etiquetar se dejan fuera (lo dice).
Sin Earth Engine.

## Recuperación tras una perturbación

`recovery_metrics` (Python y el servidor MCP; `monitoreo recovery` en la línea de comandos; `mo_recovery_metrics()` en
R; la sección **Recovery after a disturbance** de la app de Earth Engine; el asistente lo pide por su cuenta) mide cuánto
cambió una variable con una perturbación (un incendio, una helada, un alud, una plaga) y cómo se recupera, con las
métricas de las trayectorias posincendio de [Marcos et al. (2023)](https://doi.org/10.1016/j.rse.2022.113441):

- **La serie**: la serie temporal de la variable en el **área afectada** desde unos años antes del evento hasta hoy
  (mensual es lo mejor; 16 días o anual), con los pasos sin valor rellenados por interpolación lineal (`gaps` dice qué
  parte; un año rellenado no es una observación: en una serie anual, y en los mapas de recuperación, no entra en la
  referencia ni como primer año tras el evento, y sin ese primer año **no hay impacto**, en vez de uno inventado entre el
  año anterior y el siguiente), descompuesta con un **STL** robusto (Cleveland et al. 1990; MonitorEO lo calcula con código propio, igual que
  statsmodels) en estacionalidad, tendencia y resto. **El STL se ajusta por separado antes y después del evento**
  (desde el paso que lo contiene): un ajuste único suaviza la tendencia en una ventana de 13 meses, así que una caída
  brusca se reparte en ella y la tendencia empieza a bajar unos meses antes del incendio (en un incendio de septiembre
  de 2022 en el sur de España, 5 meses antes), lo que movía la inflexión (tINF, DIT) y bajaba la referencia (hasta el
  paquete 0.3.146). Con menos de dos años a un lado, ese lado toma la estacionalidad del otro y, como tendencia, la
  mediana móvil de un año (una nota lo dice).
- **La referencia**: la mediana ± 1 MAD de la serie sin estacionalidad en los `reference_years` anteriores al evento
  (3 por defecto), de los pasos que terminan antes de él: el mes (o los 16 días) que contiene el evento tiene imágenes
  de antes y de después, así que no está ni en la referencia ni en el primer año tras el evento. En una serie anual, los años son sus ventanas (el año natural, o la estación): el año cuya ventana
  contiene el evento no está ni en la referencia ni es el primer año tras él, porque parte de sus imágenes son de antes
  del evento y parte de después (un verano del 1 de julio al 30 de septiembre y un incendio el 22 de septiembre: ese
  verano queda fuera; da una estación que acabe antes del evento, p. ej. 07-01 a 09-15, para que entre en la
  referencia).
  En una serie anual, el periodo tiene que contener `reference_years` años naturales enteros antes del evento (para un evento
  de enero de 2021 y 4 años, desde el 2017-01-01: un inicio en abril dejaría una parte de 2017 en la referencia) o, con una
  temporada, otras tantas temporadas completas: con los veranos desde el 06-01, un inicio el 2017-06-01 da cuatro. Si empieza demasiado
  tarde, el error dice el inicio que sirve.
- **Magnitud**: S95, el impacto casi máximo ([Marcos et al. 2023](https://doi.org/10.1016/j.rse.2022.113441)): el
  extremo del primer año tras el evento (el percentil 5 en una bajada, el 95 en una subida) menos la mediana de
  referencia, así que negativo es un descenso. `impact` es el mismo valor; `impact_pct` e `impact_mad`, en % de la
  mediana y en MAD. `minimum_effect` es el efecto más leve de ese año: la mediana menos el percentil 95 en una bajada,
  el percentil 5 menos la mediana en una subida; positivo cuando al menos el 95 % del primer año siguió más allá de la
  mediana en el sentido del cambio, negativo cuando más del 5 % ya volvió al otro lado. **Léelos juntos**: S95 es el
  extremo de un año y sin ningún evento ya queda lejos de 0 (unas 3 MAD en una prueba con series sin quemar de Sierra
  Nevada); un efecto mínimo mayor que 1 MAD es lo que separa un cambio del ruido. **Hasta el paquete 0.3.165**, `S95`
  era la mediana menos el percentil 95 (en una bajada, el efecto mínimo de ahora, no el S95 del artículo) y
  `minimum_effect` se llamaba `severity`: no mezcles tablas ni mapas de antes y de después. Hasta el 0.3.147, `impact`
  tenía el signo contrario. `direction`
  dice si la variable bajó o subió. Esa dirección es, por defecto, la de la mediana del primer año tras el evento, que
  unos pocos pasos extremos pueden invertir: en una serie con inviernos con nieve (pocas imágenes despejadas, rellenadas
  entre el otoño y la primavera) la helada tardía de 2017 en Picos de Europa salió como un aumento del NDVI sin
  `min_coverage` y como un descenso con él. Cuando se conoce la dirección (una bajada del NDVI tras un incendio, una
  helada o una defoliación), dala: `direction='decrease'` (o `'increase'`) en Python, `--direction decrease` en la línea
  de comandos, `direction` en el servidor MCP y en R, **Dirección** en el grupo Recuperación del plugin de QGIS y
  **Dirección del cambio** en la app de Earth Engine. Decide el extremo del impacto, el signo del efecto mínimo y la
  inflexión de la tendencia de todas las series (afectada, control, diferencia) y de los eventos nulos; una nota de las
  métricas avisa cuando la mediana del primer año va en sentido contrario (el CSV tiene la dirección dada en su columna
  `direction_given`). Contra los datos, los tiempos siguen la tendencia en la dirección dada (DIT puede ser el primer
  paso tras el evento) y el impacto puede tener el otro signo: léelos con esa nota. Los eventos nulos de `placebo` toman
  la misma dirección, y el p-valor del impacto sigue siendo bilateral. `recovery_map` mantiene la dirección del primer
  año de cada píxel. La tabla de `recovery_metrics` tiene las columnas `S95`, `minimum_effect`, `impact`,
  `impact_pct` e `impact_mad`; el GeoTIFF de `recovery_map`, `S95`, `impact`, `impact_pct` e `impact_mad`.
- **Años de la referencia con datos** (desde el paquete posterior al 0.3.176): los huecos de la serie se rellenan por
  interpolación lineal, y un año rellenado no es una medida. `n_reference` cuenta los años de la referencia que tienen datos: un
  valor anual o, con pasos más finos, al menos una cuarta parte de los pasos del año (3 meses, 6 periodos de 16 días; una
  elección de MonitorEO). Con menos de 3, o con una MAD de 0 (la mitad de los valores o más son iguales), el intervalo no tiene una
  anchura útil: con un solo año no tiene ninguna, y ninguna serie estaría nunca «recuperada». Entonces `impact_mad`, `RRT_years` y
  `recovered_pct` quedan vacíos (en la diferencia también `RET_years`, que se lee en MAD), `reference_reason` en las métricas
  dice por qué, y un aviso cuenta los años y da la salida: «solo 1 de los 8 años de la referencia tiene datos (7 fuera por
  su cobertura): baja la cobertura mínima (min_coverage) o usa otro sensor». `S95`, `impact`, `impact_pct`, DIT y el RET
  de un área se mantienen, frente a la mediana de los años que hay: léelos con la misma cautela. Un RRT vacío tiene, por tanto, dos
  significados, «aún no se ha recuperado» y «no se sabe»; la línea de comandos y las notas de las métricas dicen cuál. Tres años es lo
  mínimo para calcular una MAD, no lo suficiente para un intervalo fiable (ver «Una referencia corta»).
- **Tiempos, en años desde el evento**: DIT, hasta la inflexión de la tendencia (el punto más profundo); RRT, hasta que
  la tendencia y la mediana móvil de un año vuelven al intervalo de referencia (el **tiempo de recuperación**; vacío si
  aún no se ha recuperado); RET, hasta que dos medianas anuales seguidas cambian menos de `equilibrium` (5 %): un nuevo
  equilibrio, que puede quedar por debajo de la referencia.
- **Además**: la parte de la pérdida recuperada en el último año (`recovered_pct`; vacía, desde el paquete 0.3.171, cuando el impacto
  no pasa de 1 MAD de la mediana de referencia, porque un porcentaje de una pérdida casi nula no significa nada: un
  control que apenas cambió daba un 1.030 %; esa regla quita solo los casos más claros, ver «Una referencia corta»), las anomalías estandarizadas (z) tras el evento
  frente al mismo mes de los años anteriores, el test de Mann-Kendall y la pendiente de Sen de las medias anuales antes
  y después del evento (solo de los años con datos, y ninguna con menos de 4: hasta el paquete 0.3.176 contaban los años
  rellenados, y una serie plana vista en 2000, 2002 y 2007 tenía una tendencia «significativa», p = 0,006; en un año con
  algunos pasos sin datos, la media es la de los demás sin su estacionalidad, para que los meses que faltan no la muevan), y la amplitud estacional antes y después (un cambio de fenología, p. ej. de pinar a un dosel
  caducifolio).
- **Con un área de control** (`control`: terreno sin quemar cerca, de la misma vegetación, p. ej. un anillo alrededor
  del incendio, como segundo polígono de la región): lo mismo para el control y para la diferencia afectada − control
  (un diseño BACI), que quita la variabilidad del clima de la región; en la diferencia, cuyo valor ronda 0, el
  equilibrio es un cambio de menos de 1 MAD.
- **Los huecos de las dos áreas**: el control y la diferencia usan solo los pasos con valor en las dos series, y las
  métricas rellenan los huecos de la diferencia después de restarlas. Hasta el paquete 0.3.146 cada serie se rellenaba
  por su cuenta y luego se restaban: donde el área afectada tenía un hueco y el control no (nieve en invierno, un
  `min_coverage` que una zona alcanza y la otra no), la recta trazada a través del hueco frente al valor real del
  control hacía picos en la diferencia (+0,2 a +0,4 de NDVI en los inviernos de una prueba en Picos de Europa, con un
  19 % de huecos en el área afectada y ninguno en el control), que movían S95 y la MAD. `gaps` en la respuesta tiene la
  parte de huecos de cada serie y de alguna de ellas (los pasos que rellena la diferencia), con un aviso cuando los de
  las dos áreas difieren en más de 10 puntos.
- **¿Cambió también el control?** Un control solo lo es si la perturbación no le llegó. Un incendio tiene borde, y un
  anillo alrededor es terreno que no ardió; **un temporal, una sequía, una helada o una plaga son regionales**, y un anillo
  a unos cientos de metros también los sufre: la diferencia afectada − control quita entonces una parte del impacto. Tras
  el temporal Filomena (8 de enero de 2021), el NDVI de verano del arbolado de la Casa de Campo (Madrid) bajó un 18 % y el
  del arbolado de su anillo de control un 9 %, así que la diferencia es la mitad del impacto. Las herramientas **avisan**
  cuando el control cambió en la dirección de la zona afectada: la media de su primer año frente a las de sus años de
  referencia, con una t predictiva de una cola (p < 0,10), y un
  cambio de al menos el 10 % del de la zona afectada, en las mismas medias; los años sin imágenes no cuentan. `control_change`
  en la respuesta tiene `changed` (si avisa), la p, los años de referencia y esa parte (en `recovery_map`, en el resumen, con
  la mediana de los píxeles del anillo). Un límite fijo en MAD no sirve: con 3 años de referencia, el 20 % de los controles
  sin ningún cambio quedan a más de 3 MAD por debajo de su mediana (el 13 % con 5), frente al 10 % con esta t para
  cualquier número de años (simulado, valores normales independientes). **Que no avise no prueba que el control sea
  bueno**: con 3 años de referencia, la t ve el 53 % de las bajadas de 2 desviaciones
  típicas entre años y el 91 % de las de 4 (el 64 % y el 97 % con 5 años). Y **que avise no prueba que sea malo**: un año seco baja las dos zonas, y quitar
  eso es para lo que sirve el control. Para una perturbación regional, da un control de la misma vegetación más lejano,
  donde no llegara, como otro polígono de la región, y mejor varios
  ([Underwood 1994](https://doi.org/10.2307/1942110)); cuanto más lejos, más puede diferir su clima: mira `pre_fit`.
- **¿Se distingue el impacto de un año sin el evento?** (`placebo`: `placebo=True` en Python, `--placebo` en la línea
  de comandos, `placebo: true` en el servidor MCP, `placebo = TRUE` en R): las mismas métricas con **eventos nulos**,
  el mismo día de cada año antes del evento que tiene `reference_years` de serie antes de él, cada uno sobre la serie
  hasta el evento real (y como mucho tantos años después del evento nulo como tiene la serie después del real), para
  que la perturbación real nunca entre en ellos. Es un placebo en el tiempo, como los estudios placebo de
  [Abadie et al. (2010)](https://doi.org/10.1198/jasa.2009.ap08746): sus valores son los de las métricas sin ninguna
  perturbación, con lo que varía la serie. `placebo` en la respuesta tiene, para cada serie, los eventos nulos y, para
  cada métrica (S95, minimum_effect, los impactos, DIT, RRT y RET), su valor con cada uno, el percentil del valor observado entre ellos
  y, para los impactos, el p-valor empírico (1 + los eventos nulos con un impacto al menos tan grande en valor
  absoluto) / (1 + los eventos nulos) ([North et al. 2002](https://doi.org/10.1086/341527)). Un aviso indica un impacto
  de la diferencia (del área afectada sin control) dentro de los eventos nulos (p > 0,05), o menos de 19 eventos
  nulos, con los que el p-valor no puede llegar a 0,05: hacen falta unos 22 años de serie antes del evento. En la
  helada tardía de 2017 en los hayedos de Picos de Europa, el impacto de la serie media (−3,8 MAD) quedaba dentro del
  de 200 series simuladas sin evento (−3,4 a +3,5), mientras que una helada de −0,15 durante 60 días daba −11 MAD:
  allí el mapa de z ve la defoliación, pero las métricas de recuperación de la serie media no se pueden leer. Los
  eventos nulos cercanos al real tienen menos años después (`years_after`): un tiempo (DIT, RRT, RET) se compara solo
  con los eventos nulos con al menos tantos años después como su valor, y los que no lo alcanzaron en sus años cuentan
  como más tardíos (`compared` dice con cuántos). En una serie anual, el año cuya ventana contiene el evento real no
  entra en ningún evento nulo.
- **Varias parejas a la vez** (`pairs`, en lugar de `affected` y `control`: una lista de `[afectada, control]`,
  nombres de polígonos de la región; `monitoreo recovery --pairs '[["vallado1", "entorno1"], ["vallado2",
  "entorno2"]]'`, `mo_recovery_metrics(pairs = list(c("vallado1", "entorno1"), ...))`): el mismo BACI de cada pareja
  en una llamada, p. ej. los vallados y el terreno alrededor de cada uno, rodales tratados y sin tratar, o lagos con y
  sin peces introducidos; la tabla tiene las tres series de cada pareja, y el gráfico la diferencia de cada una.
- **El gráfico**: la serie del área afectada, la misma sin estacionalidad y su tendencia (STL), la del control, el
  intervalo de referencia, el evento y los tiempos (tINF, el de DIT; tREF, el de RRT; tEQ, el de RET), con la leyenda
  debajo. En una serie anual no hay estacionalidad que quitar: una sola línea, el valor de cada año. Sus tINF y tREF se
  leen en la mediana móvil de 3 años, como dice la leyenda, así que pueden no coincidir con el mínimo de la línea.
  Donde no hay datos, la línea es fina, discontinua y sin puntos («no data: filled by interpolation» en la leyenda), y
  nunca cruza el evento, porque nadie midió lo que pasó ahí. El paso que contiene el evento cuenta como posterior, sea
  cual sea su fecha: el verano de un incendio de agosto se dibuja el 1 de julio y ya está quemado. Si esa fecha es
  anterior al evento, ninguna línea lo une con el paso de antes, porque parecería una caída previa al incendio.

En el incendio de Lanjarón (Sierra Nevada, 22 de septiembre de 2005), el NDVI de Landsat del área quemada frente a su
anillo de control, con una referencia de 10 años, da una caída del 61 % (efecto mínimo de 0,15) y un tiempo de recuperación de
6,6 años, las mismas métricas que el caso de estudio de EVEREST. El plugin de QGIS y la app de Earth
Engine también la tienen.

**Qué índice usar.** El resultado depende de la variable, y cada una mide una parte de la recuperación:

- **Bosque o matorral** quemado o talado: el **NBR** de Landsat (o de Sentinel-2, desde 2017), con paso **anual** en los meses secos. Su
  infrarrojo de onda corta responde a la humedad y a la estructura del dosel. El NDVI responde a la cubierta verde, también a la hierba y a los
  rebrotes, y suele volver antes: en los bosques del sureste de Australia, de 3 a 5 años frente a 8 a 10 con el NBR ([Hislop et al. 2018](https://doi.org/10.3390/rs10030460); ver también
  [Pickell et al. 2015](https://doi.org/10.1080/2150704X.2015.1126375), en los bosques boreales de Norteamérica). No es una regla general: en
  [un incendio forestal de Corea del Sur](https://doi.org/10.3390/rs10060918) el NDVI tardó más que el NBR, sobre todo donde la severidad fue alta. Por eso conviene mirar los dos.
- **Pastizal o cultivo**, o una **helada** que quema las hojas: el NDVI, que mide justo lo que se perdió.
- Ninguno de los dos dice la altura, la especie ni la edad. Un matorral denso puede dar el NBR del bosque que había. Para eso hacen falta LiDAR,
  el inventario forestal o el campo.

**El paso y la referencia pesan tanto como el índice.** En el incendio de Garajonay (La Gomera, 4 de agosto de 2012; unas 2300 ha del perímetro de EFFIS), la
diferencia con el control, con un valor por año (junio a septiembre), 8 años de referencia, `min_coverage` 0,5 y los mismos píxeles todos los años,
no había vuelto a su intervalo en 2026 ni con el NBR (93,9 % recuperado; entre el 55,5 y el 93,9 % en los tres últimos años) ni con el NDVI (89,2 %). Con
el NDVI **mensual** y 3 años de referencia, la misma diferencia parece recuperada a los 5,8 años: los meses de una serie con huecos varían más, su intervalo es más ancho y se
entra antes en él. Con el `min_coverage` por defecto solo queda con datos uno de los ocho años de referencia, y con uno no se puede saber nada.

### La recuperación en cada píxel

`recovery_map` (Python y el servidor MCP; `monitoreo recovery-map` en la línea de comandos; `mo_recovery_map()` en R)
cartografía dónde se ha recuperado el área: la métrica temporal de cada año del periodo (dentro de una estación, p. ej.
el verano, para que todos los años comparen la misma época), y en cada píxel las métricas de una serie anual (sin
estacionalidad: sin STL, la tendencia es una mediana móvil de 3 años), las mismas que da `recovery_metrics` con el paso
`annual` (en los píxeles con al menos 3 años con valor). Una estación que cruza el año nuevo se rechaza. Escribe un GeoTIFF con una banda cada una: `reference_median`, `reference_mad`, `S95` e `impact` (el
valor del año siguiente menos la mediana de referencia: negativo, una pérdida; las dos tienen el mismo valor),
`impact_pct` e `impact_mad` (negativos, una bajada), `direction`, `DIT_years`, `RRT_years` (el tiempo de recuperación; sin valor donde no se ha recuperado),
`RET_years`, `recovered_pct`, `n_years` y `n_reference` (los años de la referencia con datos: con menos de 3, o una MAD
de 0, `impact_mad`, `RRT_years` y `recovered_pct` no tienen valor; `without_reference` en el resumen es la parte de estos
píxeles, y `recovered_share`, la de los demás); y otro con una banda por año. Descarga todos los años, así que es para áreas
pequeñas (un incendio, un canal de aludes). En el área quemada de Lanjarón (2005), el NDVI de Landsat de los veranos de
1999 a 2025 (del 1 de julio al 30 de septiembre) a 60 m da un 41 % de los píxeles de vuelta en su referencia
(2002-2004), en una mediana de 5,8 años; con los veranos hasta el 15 de septiembre, la referencia es 2003-2005 y vuelve
un 55 % de los píxeles, en una mediana de 4,8 años: con 3 años de referencia, la parte recuperada depende mucho de
qué años sean. Las métricas de
todos los píxeles se calculan a la vez con NumPy (juntos los que tienen el mismo primer y último año con valor): 200 × 200
píxeles y 21 años tardan unos 0,1 s, con los mismos valores que píxel a píxel, y 1000 × 1000 píxeles y 35 años
unos 7 s y menos de 1 GB de memoria (100 000 píxeles a la vez). El plugin de QGIS y la app de Earth Engine no lo tienen.

- **Una referencia corta**: con pocos años de referencia, el intervalo mediana ± MAD es estrecho e incierto. Con
  valores normales independientes, un píxel sin ningún cambio solo está dentro de él un 28 % de los años con 3 años de
  referencia (36 % con 5, 43 % con 10, 46 % con 20; simulado), así que su RRT es en parte azar. Por lo mismo, un
  impacto de más de 1 MAD no demuestra un cambio: con 3 años lo supera por azar un 72 % de los casos sin ningún cambio
  (y aún un 41 % queda más allá de 3 MAD), y `impact_mad` puede ser enorme solo porque 3 valores parecidos dan una MAD
  casi nula. `recovery_map` y, desde el paquete 0.3.171, `recovery_metrics` avisan por debajo de 5 años. Da más años
  (`reference_years`) si las imágenes lo permiten, y mira `impact_pct`, la diferencia con el control y los eventos nulos
  (`placebo`).
- **La distribución nula del anillo de control** (`ring`: `ring=True` en Python y R, `--ring` en la línea de comandos,
  `ring: true` en el servidor MCP, o las opciones de [el anillo de control](#el-anillo-de-control)): las mismas métricas
  en los píxeles del anillo alrededor del área, emparejados por estratos de altitud y orientación, que no tuvieron la perturbación. Sus valores
  son lo que dan las métricas sin ella: `null` en el resumen tiene sus píxeles, la parte con RRT y sus percentiles 50 y
  90, y los percentiles 2,5 y 97,5 de su impacto (y en %). La banda `beyond_null` es 1 en los píxeles del área afectada
  cuyo impacto está fuera de esos percentiles (un impacto que el terreno sin perturbar no tiene), 0 dentro; las demás
  bandas son solo las del área afectada. En Lanjarón (veranos hasta el 30 de septiembre, 3 años de referencia), el 82 %
  de los píxeles del anillo también tienen RRT (una mediana de 3,8 años) y el impacto del 95 % está entre −18 % y
  +6 %, mientras que el 76 % de los píxeles quemados queda fuera: el impacto del incendio es claro, su tiempo de
  recuperación mucho menos. El anillo no siempre es del mismo ecosistema (ver [el anillo de control](#el-anillo-de-control)):
  solo es una distribución nula donde es comparable.

### El mayor cambio de cada píxel (LandTrendr)

`breaks_map` (Python y el servidor MCP; `monitoreo breaks-map` en la línea de comandos; `mo_breaks_map()` en R; **Mapa
de cambios (LandTrendr)** en la app de Earth Engine y en el plugin de QGIS, y el asistente, con sus modelos de la nube)
cartografía cuándo y cuánto cambió cada píxel con LandTrendr ([Kennedy et al. 2010](https://doi.org/10.1016/j.rse.2010.07.008);
en Earth Engine, [Kennedy et al. 2018](https://doi.org/10.3390/rs10050691)): toma la métrica temporal de cada año (dentro
de una estación, p. ej. el verano; al menos 6 años) y ajusta a la serie de cada píxel unos segmentos rectos unidos en
vértices (como mucho `max_segments`, 6), quitando los picos de un año y quedándose con el modelo más sencillo cuyo
ajuste se acerca al del mejor (los parámetros de la tabla 1 de Kennedy et al. 2018). De los segmentos, el de mayor
cambio en la dirección de la perturbación (`direction`: `decrease`, una pérdida, como el NDVI tras un incendio, o
`increase`), u [otro](#qué-cambio-de-un-píxel-con-varios), da las bandas del GeoTIFF:

- `year`: el primer año del cambio, el siguiente al vértice donde empieza (el vértice es el último año antes de él),
  como el año de detección de LandTrendr: un incendio de septiembre de 2022 visto en los veranos es un cambio de 2023;
- `magnitude`: el valor ajustado al final menos al principio (negativo en una bajada), en la unidad de la variable;
- `duration_years`: los años del segmento (1: brusco, un incendio, una corta; varios: gradual, un decaimiento, una
  sequía);
- `pre_value`: el valor ajustado antes del cambio; `rate`: la magnitud por año;
- `rmse`: la raíz del error cuadrático medio del ajuste de toda la serie; `n_segments`: los segmentos del modelo;
- `year_latest`: el último año en que pudo empezar el cambio. Es `year`, salvo cuando el píxel no tiene valor en los años
  justo antes de que se vea el cambio: un píxel con valor en 2010 y en 2013 pero no entre ellos, cuya caída se ve en
  2013, tiene `year` 2011 y `year_latest` 2013. Las herramientas lo escriben **2011-2013**: las imágenes no dicen en cuál
  de esos años empezó, así que no leas ese píxel como un cambio de 2011.

#### Qué cambio de un píxel con varios

El mayor cambio de un píxel es a menudo un descenso lento de diez o veinte años, que tapa un incendio o una corta del
mismo píxel. En la Sierra de Baza (los bosques de CORINE 2000, el LSWI de Landsat en julio y agosto de 1985 a 2026, a
60 m), el mayor cambio de 12.300 de las 22.000 ha con cambio es gradual. Estas opciones eligen otro segmento; todas se
aplican antes de elegir, de modo que un píxel cuyo mayor cambio no pasa puede dar otro:

- `sort`: `greatest` (el mayor, por defecto), `fastest` (el más corto y, de esos, el mayor) o `newest` (el último), como
  los mapas de cambio de [LT-GEE](https://emapr.github.io/LT-GEE/working-with-outputs.html);
- `max_duration`: solo los cambios que duran como mucho esos años; `3` deja los bruscos;
- `change_years`: solo los que empiezan entre dos años, p. ej. `[2012, 2020]`;
- `min_magnitude`: solo los de al menos ese tamaño. Dalo con los otros tres: sin él, el cambio de un píxel que
  encuentran es a menudo su ruido, y un aviso lo dice.

Donde las imágenes tienen un hueco, al principio o al final de un cambio, las herramientas conceden el beneficio de la
duda: un cambio pasa `max_duration`, y cuenta como brusco en el resumen, si pudo ser así de corto, y `change_years` si alguno de los años en que pudo empezar está entre ellos.

El resumen da las hectáreas por el año en que empieza el cambio, los **bruscos** (3 años como mucho) aparte de los
**graduales**, porque el año de un descenso lento (el vértice donde empieza una recta de muchos años) dice mucho menos
que el de una caída. Tres años es el límite de los ejemplos de LT-GEE: una convención, no una propiedad
de los datos. Las hectáreas son las de los píxeles del mapa, sin corregir por sus errores: para una superficie
con su intervalo de confianza, toma una muestra de puntos
([Exactitud de un mapa de clases y áreas ajustadas](#exactitud-de-un-mapa-de-clases-y-áreas-ajustadas)).

**Un modelo sin vértice no es una ruptura.** LandTrendr solo se queda con un modelo con vértices si su prueba F tiene un
p-valor menor que `pval_threshold` (0,05), y rechaza una recuperación más rápida que 1 / `recovery_threshold` años
(0,25: 4 años como mínimo). Con pocos años, o con una recuperación rápida (un matorral mediterráneo que rebrota en 2 o 3
años tras un incendio), puede rechazar todos los modelos con vértice, y el píxel se queda con una recta de su primer
año al último (un segmento, `n_segments` 1): en un incendio de 2022 en el sur de España con 9 veranos, el 45 % de los
píxeles quemados no tenía vértice, y su «mayor cambio» era una recta lenta en todo el periodo en vez de la caída de
2023 (su RMSE 0,089 de NDVI frente a 0,012 en el resto). Desde el paquete 0.3.147 esos píxeles no tienen cambio (solo
`rmse` y `n_segments` 1), el resumen los cuenta (`no_vertex`, `no_vertex_share`) y un aviso lo dice cuando son más del
20 % de los píxeles con modelo, o cuando el periodo tiene menos de 15 años (LandTrendr se diseñó y probó con series de
20 años o más). `recovery_threshold` (1: se admite una recuperación de un año) y `pval_threshold` (p. ej. 0,1) relajan
los dos filtros (`--recovery-threshold` y `--pval-threshold` en la línea de comandos); mira la banda `n_segments` al
cambiarlos.

**La fecha de un cambio que empieza en el primer año no es fiable.** LandTrendr ajusta sus rectas desde el primer valor
de la serie hasta el último ([Kennedy et al. 2018](https://doi.org/10.3390/rs10050691)), así que el primer año con datos
de un píxel siempre es un vértice, pase lo que pase en él. Un cambio que sale de ahí lleva la fecha del año siguiente
(`year`: 1986 en una serie desde 1985), pero puede ser más antiguo que las imágenes, o venir de un primer año bajo (en
un aumento) o alto (en un descenso), p. ej. con una sola imagen: no hay años anteriores con los que saberlo. Por lo
mismo, pudo durar más de lo que dice `duration_years`, también los bruscos. Las herramientas lo dicen así:

- el resumen los cuenta (`from_first`, `from_first_share`) y la tabla tiene sus hectáreas, **Inicio no visto (ha)**;
- la leyenda y los textos escriben **≤ 1986** (ese año o antes) cuando los cambios de ese año son así (al menos el
  95 %);
- un aviso cuando son más del 20 % de la superficie con cambio, con los años que dar en `change_years` para quedarte con
  los cambios cuyo inicio se vio (`[1987, 2026]`), salvo que esos años quitaran también más del 20 % de estos. Si hay
  imágenes anteriores, es mejor empezar antes la serie.

Se cuenta en cada píxel: si en 1984 las imágenes solo cubren una parte de la región, los demás píxeles empiezan en 1985,
y sus cambios sin inicio llevan la fecha de 1986.

Lo comprobamos con el NDVI de Landsat de los veranos (del 1 de julio al 15 de septiembre, mediana, a 60 m) en siete
áreas de 12 × 11 km de España, Portugal y Francia, unos 700 píxeles en cada una y `min_magnitude` 0,1: la misma serie
empezada en 1990, 1995, 2000 y 2005, comparada con la que empieza en 1985. Con la serie larga, su inicio se mueve un año
como mucho en:

| Cambio de la serie corta | Aumentos | Descensos |
|---|---|---|
| Empieza en su primer año | 20 % (1.303 cambios) | 19 % (648) |
| Empieza después | 44 % (2.446) | 71 % (4.111) |

De los que empiezan en el primer año, el 59 % de los aumentos y el 43 % de los descensos eran más antiguos, y en el
resto la serie larga no tiene, en esos años, un cambio en esa dirección. Los porcentajes cambian mucho entre áreas (del
2 al 64 % en los descensos del primer año), y la serie larga es una referencia mejor, no la verdad: también empieza en
algún año. Dos consecuencias: la fecha de un **aumento** es insegura aunque no empiece en el primer año (menos de la
mitad se mantiene), así que no la des como la de un suceso; y el 20 % del aviso es un acuerdo, como el de los píxeles
sin vértice, no un umbral estadístico. En esas siete áreas, desde 1985, lo pasan 6 de los 7 mapas de aumentos y 2 de los
7 de descensos: en un mapa de aumentos, espera el aviso. Los mismos píxeles cuentan en las cuatro fechas de comienzo,
así que los números de cambios no son muestras independientes.

**Una recuperación rápida puede dar también un falso cambio gradual**, sin ningún aviso. En una serie de 1985 a 2026
inventada para esta prueba, en 0,8 salvo 0,3 en 2006 y 2007, el `recovery_threshold` por defecto (0,25) da un descenso de
0,13 en 22 años desde 1986, y con `max_duration` 3 el píxel no tiene cambio; con 1, la caída de 2006, de 0,5 en un año.
Para los incendios de matorrales, calcula también el mapa con `recovery_threshold` 1 y compáralos.

**Un cambio no es una perturbación**: todo píxel tiene un mayor cambio, también el ruido de uno sin perturbar.
`min_magnitude` (positivo, en la unidad de la variable, p. ej. 0,1 de NDVI) deja solo los cambios de al menos ese
tamaño; elígelo mirando su distribución en un área sin perturbar (como el anillo de control). **El año es el del
segmento, no el del evento**: alrededor de Lanjarón, con el NDVI de Landsat de los veranos (del 1 de julio al 15 de
septiembre, antes del incendio del 22 de septiembre de 2005) de 1999 a 2015 a 60 m y `min_magnitude` 0,1, el 97 % de
los píxeles con cambio lo empiezan en 2005 (59 %) o 2006 (37 %): donde la sequía de 2005 ya había bajado el NDVI, el
segmento empieza en el vértice de 2004. Por la misma razón, solo el 56 % de los cambios es de un año. Tarda unos segundos
en un área de 30 km², y menos de un minuto en los 500 km² de la Sierra de Baza a 60 m. CCDC
([Zhu y Woodcock 2014](https://doi.org/10.1016/j.rse.2014.01.011)), que ajusta modelos armónicos a todas las imágenes en
vez de a un valor por año, no está.

### El anillo de control

Sin un área de control dibujada a mano, `ring` (`ring=True` en Python y R, `--ring` en la línea de comandos, `ring:
true` en el servidor MCP, la casilla **Anillo de control alrededor de la región (área afectada)** en la app de Earth
Engine) construye una
alrededor del área afectada, la región (p. ej. el perímetro de un incendio de `burn_severity`), como hicieron los casos
de estudio de EVEREST:

- **El anillo**: el terreno de `gap` (150 m) a `gap` + `width` (1.500 m) del área afectada, sin el terreno a menos de
  `gap` de `exclude` (una región: otros incendios o perturbaciones; o `"effis"`, ver abajo) y solo dentro de `within` (una región, p. ej. el
  espacio protegido).
- **El emparejamiento, por estratos** (`strata`, por defecto): los píxeles de las dos áreas se agrupan en estratos de
  altitud (bandas de 100 m) y orientación (8 sectores de 45°: norte, noreste, este, etc., y los píxeles llanos aparte) del DEM de
  Copernicus, y los píxeles del anillo de cada estrato se conservan al azar (con una semilla fija en una malla de 30 m,
  para que todas las imágenes y herramientas conserven los mismos) en la proporción de ese estrato en el área afectada: el anillo tiene entonces la misma
  distribución de altitud y orientación que el área afectada. Es un emparejamiento exacto con categorías amplias (CEM,
  *coarsened exact matching*; [Iacus, King y Porro 2012](https://doi.org/10.1093/pan/mpr013)) que conserva píxeles en
  vez de ponderarlos, así que es una condición de where como las demás (`{"strata": {...}, "affected": <el área
  afectada>}`, en el where de la respuesta). Los estratos del área afectada sin píxeles en el anillo, y los que tienen
  menos píxeles del anillo para los suyos, hasta un 5 % del área afectada, se dejan fuera de las dos, así que la serie
  afectada también los pierde (`strata.dropped_share` dice cuánto; un aviso por encima del 5 %, o si quedan menos de
  100 píxeles del anillo). Los estratos son de píxeles de 30 m: una serie calculada con píxeles más gruesos (MODIS, 250
  m o más) mezcla varias altitudes y orientaciones en cada uno, y su equilibrio puede ser peor de lo que dice el SMD a
  30 m (un aviso por encima de 60 m).
  `strata` admite `{"elevation_step": 50, "aspect_classes": 8}` (o 0: sin orientación), o `false`: entonces los
  píxeles de las dos áreas son solo los que están entre los percentiles 5 y 95 de la altitud del área afectada (el
  emparejamiento hasta el paquete 0.3.146; `match` admite también la pendiente). En un incendio de 2022 en el sur de
  España, ese emparejamiento dejaba una SMD de la altitud de 0,86 (ver el equilibrio, abajo).
- **Los píxeles del análisis** (`pixels` y `scale` en `ring` de la respuesta): los estratos conservan solo una parte del
  anillo y, con datos gruesos, quedan muy pocos. En Sierra Bermeja (2021, `{"effis_id": 55350}`), el anillo por defecto
  sin los demás incendios tiene 13 píxeles de 500 m de la ET de MODIS, y uno de 1.500 m desde 1.000 m, ninguno. Con
  menos de 30 hay un aviso que propone un anillo más ancho, contado antes en Earth Engine (el número de píxeles no
  crece siempre con la anchura, así que no se extrapola); sin ninguno, el cálculo se para con un error. Treinta es una
  regla práctica, no una garantía: los píxeles vecinos se parecen, así que son menos observaciones independientes de
  las que parecen, y un anillo más ancho coge terreno más distinto (mira el equilibrio). Una escala de 30 m no ayuda
  con MODIS: repite el mismo píxel de 500 m, y se cuentan los de 500. La búsqueda dura como mucho 90 s; si no acaba, el
  aviso lo dice. En `recovery_map`, con menos de 30 píxeles de control con impacto, `beyond_null` queda vacío: con uno
  solo, todo parecía fuera de lo normal.
- **La separación y el píxel**: con un `gap` menor que el píxel, los del borde mezclan terreno quemado y sin quemar, y
  el control lleva parte del incendio: un aviso pide un `gap` de al menos un píxel.
- **Los otros incendios**: si la región es un área quemada de EFFIS (`effis_id`), se buscan en EFFIS las demás del
  periodo que tocan el anillo, y un aviso da sus ID listos para `exclude`. En Sierra Bermeja, el incendio de 2022
  (203085, 5.042 ha) toca el de 2021: dejarlo dentro de un anillo de 6.000 m baja la ET anual del control de 2022, frente
  a la mediana de 2018-2020, de −11 % a −15 % (MODIS, 188 y 204 píxeles). Con `exclude: "effis"` se dejan fuera todas y se dice cuáles; el asistente lo hace solo. EFFIS no tiene todos
  los incendios pequeños, y empieza en 2000: si el periodo empieza antes, un aviso dice que los
  anteriores no se han buscado. Tampoco se buscan los de antes del periodo, aunque su terreno aún se recupere: empieza
  el periodo antes o da sus ID. Si EFFIS no contesta, se avisa de que no se ha excluido nada y el cálculo sigue. La app de
  Earth Engine no puede consultar EFFIS.
- **Qué da**: las series del área afectada, del anillo y de su diferencia (`affected - control`) en `time_series`, y
  las métricas de las tres en `recovery_metrics`; `control_ring` (`monitoreo ring`, `mo_control_ring()`) escribe las
  dos áreas en un GeoPackage, con sus hectáreas y el where que las empareja.

Alrededor de las 3.383 ha quemadas en Lanjarón en 2005, el anillo tiene 5.142 ha, y el emparejamiento por percentiles
tomaba los píxeles entre 1.300 y 2.292 m. El anillo no siempre es del mismo ecosistema: míralo en el mapa y añade condiciones de where (una
cubierta) o dibuja otro control cuando no lo sea. Las islas sin quemar del interior del perímetro que quedan a más de
`gap` del terreno quemado forman parte del anillo, como en los casos de EVEREST.

**¿Es un buen control?** Los estratos igualan la distribución de la altitud y la orientación, dentro de sus bandas y
sectores, pero no la de la pendiente ni la de la vegetación (los percentiles, sin estratos, solo recortaban las colas
de la altitud). Los estratos gruesos dejan diferencias dentro de ellos: con 4 sectores de 90°, el sector oeste del
anillo de Lanjarón miraba más al noroeste que lo quemado, y la *northness* difería en 0,24 desviaciones típicas; con 8
sectores, en 0,03 (y la altitud en 0,01). Por eso cada análisis con anillo comprueba dos cosas:

- **El equilibrio de los píxeles** (`balance` en la respuesta de `control_ring` y en `ring` de `time_series` y
  `recovery_metrics`; una línea bajo el anillo en la app de Earth Engine): la media de la altitud, la pendiente y la
  orientación norte (*northness*, el coseno de la orientación: 1 al norte, −1 al sur) en los píxeles que quedan de
  cada área, después de todas las condiciones de where, y su diferencia de medias estandarizada (SMD, *standardized
  mean difference*): (media del área afectada − media del anillo) / √((varianza de una + varianza de la otra) / 2).
  No tiene unidades, así que compara covariables de unidades distintas, y no depende del número de píxeles (un test
  sí: con miles de píxeles, cualquier diferencia mínima es «significativa»). Es el diagnóstico de equilibrio de los
  estudios observacionales emparejados ([Austin 2009](https://doi.org/10.1002/sim.3697);
  [Stuart 2010](https://doi.org/10.1214/09-STS313)). Un |SMD| por encima de 0,25 avisa de un desequilibrio que la
  diferencia afectada − control puede arrastrar: prueba otra anchura del anillo, añade condiciones (una cubierta, la pendiente) o
  usa otro control.
- **El ajuste antes del evento** (`pre_fit` en la respuesta de `recovery_metrics` con un control, con el anillo o en
  cada pareja de `pairs`; una línea bajo la tabla en la app): un diseño BACI (*Before-After Control-Impact*,
  [Stewart-Oaten et al. 1986](https://doi.org/10.2307/1939815)) supone que, antes del evento, la diferencia afectada −
  control es estable. Se comprueba en los pasos de los años anteriores al del evento con: `r`, la correlación de
  Pearson de las anomalías de las dos series (cada valor menos la media de su mes o de sus 16 días en esos años; los
  valores en una serie anual), porque la estacionalidad sola correlaciona dos series cualesquiera; `difference_sd`,
  la desviación típica de la diferencia (el ruido frente al que se ve su cambio tras el evento); y `trend`, el test de
  Mann-Kendall (con su corrección de continuidad) y la pendiente de Sen de las medias anuales de la diferencia. Avisa
  cuando la diferencia tenía una tendencia significativa (0,05) o cuando las anomalías no van juntas (r ≤ 0). Con 4
  años antes del evento, el test de Mann-Kendall no puede ser significativo: sin aviso no quiere decir que no haya
  divergencia, solo que no se puede comprobar con tan pocos años.

En Lanjarón, el anillo está equilibrado (|SMD| de 0,04 en la altitud, 0,05 en la pendiente y 0,12 en la orientación
norte) y el NDVI de MODIS de 2001 a 2004 del área quemada y del anillo va junto (r de sus anomalías 0,88, sin tendencia
de la diferencia). No es un emparejamiento píxel a píxel (Mahalanobis, *propensity score*) ni un control sintético:
el diagnóstico dice si el anillo sirve; si no sirve, la solución es cambiar el control.

## Limitaciones y errores

Todas las herramientas de MonitorEO muestran este aviso:

> Tanto los datos de entrada (imágenes de satélite, modelos y mapas) como los algoritmos de MonitorEO están sujetos a
> errores y en continua revisión, por lo que los resultados pueden cambiar de una versión a otra. Los tests
> estadísticos pueden dar falsos positivos (un cambio que no es real) y falsos negativos (un cambio real que no se
> detecta). Contrasta los resultados con datos de campo u otras fuentes independientes antes de tomar decisiones con
> ellos.

### Errores de los datos de entrada

- **Nubes, sombras, nieve y aerosoles.** Se descartan con las máscaras de cada producto, que se equivocan: dejan pasar
  nubes y quitan píxeles buenos ([Foga et al., 2017](https://doi.org/10.1016/j.rse.2017.03.026), las comparan en
  Landsat). Ver [Filtros por píxel](#filtros-por-píxel).
- **Sensores y satélites.** Cambian de calibración, de órbita y de bandas, y pueden dejar huecos o saltos en una serie
  que no son del ecosistema.
- **Índices y modelos.** Un índice no mide directamente lo que se quiere saber (el NDVI no es biomasa), y el clima, la
  producción primaria o la evapotranspiración son modelos, con sus propios errores y un píxel a veces mucho mayor que
  la zona de estudio.
- **Mapas de clases.** Los de usos del suelo, y los de severidad de un incendio, tienen píxeles mal clasificados:
  contar píxeles puede dar superficies sesgadas ([Olofsson et al., 2014](https://doi.org/10.1016/j.rse.2014.02.015)). Ver
  [Exactitud de un mapa de clases y áreas ajustadas](#exactitud-de-un-mapa-de-clases-y-áreas-ajustadas).

### Errores de los algoritmos

El código y los métodos de MonitorEO se revisan continuamente, y los proveedores reprocesan sus datos. Por eso el
mismo análisis puede dar otro resultado con otra versión. El [registro de
cambios](https://github.com/monitoreo-obsnev/monitoreo#changelog) dice qué se corrigió en cada una, y el README de los
ficheros guarda la versión con la que se calcularon: cítala. Si algo no cuadra, avísanos con el botón **Suggest a
change or report an error** de las herramientas o en los
[issues](https://github.com/monitoreo-obsnev/monitoreo/issues).

### Falsos positivos y falsos negativos

| | Hay un cambio real | No hay un cambio real |
|---|---|---|
| **El test da significativo** | acierto | **falso positivo** (error de tipo I) |
| **El test no da significativo** | **falso negativo** (error de tipo II) | acierto |

- **Falso positivo.** Con α = 0,05 y sin ningún cambio, unos 5 de cada 100 tests salen significativos por azar. Son
  más si se hacen muchos tests (uno por píxel, zona, mes o variable) y se destacan solo los significativos ([Wilks,
  2016](https://doi.org/10.1175/BAMS-D-15-00267.1)), o si cada año depende del anterior. En los mapas, la [tasa de
  falsos descubrimientos](#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia) los limita, no los elimina. En las
  series, el p-valor de MK-AR1 tiene en cuenta que los [años
  dependan entre sí](#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw), pero también tiene límites, y con
  pocos años Hamed-Rao y TFPW pueden dar más falsos positivos que Mann-Kendall.
- **Falso negativo.** Con pocos años, mucha variación entre años o un cambio pequeño, el test no ve cambios reales.
  **No significativo no quiere decir que no haya cambio**, sino que estos datos no lo demuestran.
- **El p-valor no es la probabilidad de que el cambio sea real**, ni mide si es grande o importa en el ecosistema
  ([Wasserstein y Lazar, 2016](https://doi.org/10.1080/00031305.2016.1154108)). Mira también su tamaño (la pendiente
  de Sen, la diferencia) y sus unidades.

### Qué hacer antes de usar un resultado

- Lee los avisos del resultado, y cuántas imágenes, años y píxeles válidos tiene.
- Decide la variable, el periodo, la región y el umbral antes de ver el resultado, y di cuántos análisis has probado.
- Mira si se repite con otro sensor, otro índice u otro periodo parecido. Si comparten datos, no son pruebas
  independientes.
- Contrástalo con datos de campo, ortofotos u otras fuentes independientes, sobre todo si de él depende una decisión
  de gestión.

## Ficheros que se generan

- **CSV**: una fila por región y paso (series), por región y parte del año (tendencias y comparaciones), con las
  columnas de los datos y, al final, con qué se hicieron (variable, sensor, paso, métrica, estadístico, unidad y
  píxel en metros). **Las celdas vacías son datos que faltan** (sin píxeles válidos o sin imágenes); un 0 es un 0 de
  verdad.
- **PNG**: las gráficas de series, tendencias y comparaciones, y las vistas previas de los mapas.
- **GeoTIFF**: float32, NoData −9999, con nombres de banda (`value`, o `slope`, `tau`, `z`, `p_value`,
  `intercept`, `n`, o `difference`, `reference`, `other`, o `red`, `green`, `blue` del
  [color verdadero](#color-verdadero-rgb-de-las-imágenes)) y sus unidades; el de una capa categórica (`ECOREGION`,
  `BIOME`) tiene los códigos de las clases, sin unidad, y el nombre de cada código en su README y en el metadato
  `classes`. Sus metadatos (se ven con `gdalinfo` o en
  las propiedades de la capa en QGIS) dicen qué los hizo: `call` (la herramienta y sus argumentos),
  `monitoreo_version`, `computed` (fecha y hora, ISO 8601), `monitoreo` (variable, colección, fórmula, periodo,
  métrica, unidad y filtros por píxel) y `references`.
- **README**: junto a los ficheros de cada resultado, `<nombre>.README.txt`, para que se entiendan sin MonitorEO:
  qué se calculó y cómo, cada columna del CSV o banda del GeoTIFF con su unidad, los valores que faltan, la llamada que
  lo reproduce en Python y las referencias que hay que citar. Una receta (`download_variables`) escribe `README.txt`
  en cada carpeta, con todos sus ficheros. Si dos resultados se llaman igual salvo por la extensión (`mapa.tif` y
  `mapa.pdf`), el segundo lleva la suya (`mapa.pdf.README.txt` y `mapa.pdf.parameters.json`), y ninguno pisa al
  otro. La respuesta de cada herramienta da su ruta (`readme`); el asistente lo
  enlaza y el plugin de QGIS lo guarda junto al CSV.
- **Parámetros**: junto a los ficheros de cada resultado, `<nombre>.parameters.json`, los parámetros del análisis,
  para repetirlo en cualquier herramienta ([abajo](#parámetros-de-un-análisis)). La respuesta de cada herramienta da su
  ruta (`parameters`).
- **Unidades**: en los textos y gráficas, como se leen (°C, kg/m²/8 días); en los ficheros, en
  [UDUNITS](https://docs.unidata.ucar.edu/udunits/current/), las unidades de las convenciones CF que leen R, Python
  (xarray, cf-units) y GDAL: `1` (adimensional, como los índices), `degC`, `kg m-2 (8 day)-1`, `J m-2 day-1`,
  `mg m-3`, y las tendencias por año (`year-1`, `degC year-1`). Están en las columnas `unit` y `slope_unit` de los
  CSV, en las unidades de las bandas y en `udunits` de los metadatos. Los códigos de las clases de una capa categórica
  no tienen unidad, ni siquiera `1`: como los valores de bandera de las convenciones CF, lo que es cada código lo dicen
  sus clases.

## Parámetros de un análisis

Los parámetros de un análisis se guardan en JSON, el mismo en todas las herramientas (paquetes de Python y R, línea de
órdenes, servidor MCP, asistente, plugin de QGIS y app de Earth Engine), para repetirlo, para repetirlo cambiando un
parámetro (otra región, variable o periodo), para compartirlo (en un correo, un issue o los métodos de un artículo) o
para llevarlo de una herramienta a otra:

```json
{"monitoreo": "0.3.52", "analysis": "time_series",
 "parameters": {"region": {"wdpa_id": 389011}, "variable": "NDVI", "sensor": "Sentinel-2",
                "start": "2021-01-01", "end": "2023-12-31", "step": "monthly", "metric": "mean", "stat": "mean"}}
```

`analysis` es la función del paquete de Python que lo calcula (`time_series`, `download_image`, `trend_table`,
`compare_series`, `burn_severity`...) y `parameters`, sus argumentos, con sus nombres (los de R, la línea de órdenes y
el servidor MCP también), sin sus ficheros: cada herramienta escribe los suyos. Cada resultado que escribe ficheros los
escribe junto a ellos, `<nombre>.parameters.json`, y todas las herramientas los guardan y los aplican. La
recuperación tras una perturbación (`recovery_metrics`, `recovery_map`), su anillo de control (`control_ring`), las
anomalías (`anomalies`) y el recuento de imágenes (`image_count`) también los escriben, y `monitoreo run`, los paquetes
de Python y R y el servidor MCP los repiten; el plugin de QGIS y la app de Earth Engine, que no calculan esos análisis,
lo dicen.

Al aplicarlos, lo que no se puede aplicar se deja fuera y se dice, con la razón: un parámetro que el análisis no tiene
en esta versión, una variable o un sensor que no están en el catálogo, una salida (`csv`, `path`) o, en QGIS y en la app
de Earth Engine, lo que no pueden poner (un valor que una lista no tiene, un tipo de región que la app no tiene).
`monitoreo` es la versión que los guardó: si se aplican en otra, la nota lo dice.

## Referencias de los resultados

Cada resultado dice qué citar con él, con su DOI:

- el artículo de la **fórmula o el algoritmo** de la variable (p. ej. Tucker, 1979, para el NDVI; Huete et al., 2002,
  para el EVI y el NDVI de MODIS; Beven y Kirkby, 1979, Marthews et al., 2015, y Zevenbergen y Thorne, 1987, para el
  TWI; Dinerstein et al., 2017, para las ecorregiones y los biomas), salvo en su [color verdadero](#color-verdadero-rgb-de-las-imágenes), que no muestra
  sus valores (excepto con la métrica max o min, con la que la variable elige la imagen de cada píxel);
- sus **conjuntos de datos de Earth Engine**, citados como sugieren sus páginas del
  [catálogo de Earth Engine](https://developers.google.com/earth-engine/datasets) (p. ej. el DOI del producto MODIS
  MOD13Q1.061, o los de las colecciones de Landsat del periodo); los que se dan por su ID, como dice su ficha en el
  catálogo de datos de Earth Engine o en el catálogo de la comunidad de GEE, con las líneas de crédito de los datos
  Copernicus Sentinel, el Copernicus DEM y Landsat
  ([Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id));
- los **filtros por píxel** (Cloud Score+ y la SCL de Sen2Cor en Sentinel-2, CFMask en Landsat);
- el **método**: Mann (1945), Kendall (1938) y Sen (1968) en las tendencias, y Hamed y Rao (1998), Marriott y Pope (1954) y
  van Giersbergen (2005), o Yue et al. (2002), en sus correcciones por autocorrelación; García y Caselles (1991) y Key y Benson
  (2006) en el dNBR; Parks et al. (2014) y Silva-Cardoza et al. (2022) en el RBR; Miller y Thode (2007) y Howe et
  al. (2022) en el RdNBR, Veraverbeke et al. (2010) en el NBR de MODIS, y Pearson (1896) en el coeficiente de
  variación;
- la **región**: la WDPA (con el mes de la versión usada), las ecorregiones de RESOLVE (Dinerstein et al., 2017),
  también para un bioma, FAO GAUL o Global Islands, y también la de su `within` (un bioma en un país cita RESOLVE y FAO
  GAUL);
- **Google Earth Engine** (Gorelick et al., 2017), donde se calcula todo, y **MonitorEO**.

Con ellas van los **créditos** que piden las condiciones de uso de los datos, como *Contains modified Copernicus
Sentinel data 2018-2021*, *Landsat Collection 2 Level-2 data courtesy of the U.S. Geological Survey*, *MERIT Hydro
v1.0.1 © its developers (Yamazaki et al. 2019), licence CC BY-NC 4.0 or ODbL 1.0* o *Ecoregions2017 © Resolve, CC BY
4.0, rasterized by MonitorEO*. Dónde están:

- **Python**: `references` y `credits` en la respuesta de cada función de `monitoreo.services`; `describe_variable()`
  da las de una variable, y `monitoreo.references.cite(herramienta, argumentos)` las de cualquier llamada.
- **R**: `mo_references(x)` imprime las de un resultado (están en los atributos `references` y `credits` de los
  data.frame y en los elementos de las listas); `citation("monitoreo")` da MonitorEO y Earth Engine.
- **Servidor MCP y asistente**: en cada respuesta; el asistente las muestra en **How to cite it** de cada resultado,
  y su informe imprimible termina con todas, numeradas, cada resultado con los números de las suyas.
- **Plugin de QGIS**: en la ayuda ⓘ de la variable y de las tendencias, al final de la ventana de cada resultado y en
  las propiedades de cada capa (Información, resumen).
- **Visor de resultados**: al final de cada informe, cada resultado con los números de las suyas.

El catálogo (`catalog.json`) guarda la bibliografía (`references`), cómo citar cada conjunto de datos de Earth Engine
(`datasets`), las referencias de cada variable y método y las tablas de clases de las capas categóricas (`classes`:
el código, el nombre y el color de cada ecorregión y de cada bioma).

### Qué es cada variable: enlaces a este manual

Junto a los resultados de una variable hay un enlace a su sección en [Qué mide cada variable](#qué-mide-cada-variable):
qué mide, cómo se calcula y sus referencias. Hay uno por cada variable del resultado: la variable, la del eje derecho
de un perfil (`other_variable`), la de las zonas y las de las condiciones de `where` (las máscaras de cobertura del
suelo no son variables). Las variables que se explican juntas comparten un enlace, como ELEVATION y SLOPE, el clima o
BIO01 a BIO19. La severidad de incendios enlaza a [Severidad de incendios (dNBR)](#severidad-de-incendios-dnbr) y a las
secciones de su índice. Los datos de Earth Engine por su ID enlazan a [Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id).
Dónde están:

- **Python**: `manual` en la respuesta de cada función de `monitoreo.services` (también en los mapas de geemap de
  `monitoreo.notebook`): `[{'variable', 'title', 'url', 'url_es'}]`, con el enlace de la página en inglés (`url`) y el
  de la página en español (`url_es`). `monitoreo.wiki.variable_section('NDVI')` da el de una variable.
- **R**: `mo_manual(x)` imprime los de un resultado y los devuelve (`mo_manual(x, "es")`, las páginas en español).
- **Línea de comandos**: una línea `What NDVI is: <enlace>` tras la línea del resultado.
- **Servidor MCP**: `manual` en cada respuesta, para que el modelo dé el enlace junto a los resultados.
- **Asistente**: «What it is (manual)» en la tarjeta de cada resultado, en el idioma de tu pregunta, y bajo cada
  resultado de su informe.
- **Plugin de QGIS**: al final de la ventana de cada resultado y en las propiedades de cada capa (Información,
  resumen), bajo «What it is (manual of MonitorEO)».
- **App de Earth Engine**: «Qué es (manual)» bajo los resultados, en el idioma de la app.
- **Visor de resultados**: bajo cada resultado de un informe.
- **README de los archivos**: una línea `What NDVI is: ...` con los dos enlaces.

## Cuota y tiempos

Sin proyecto propio, todo se calcula con la cuenta compartida de MonitorEO (en Python, con `mo.init(shared=True)`;
[condiciones de uso](#condiciones-de-uso-de-la-cuenta-compartida)), cuya cuota comparten todos sus usuarios; con tu proyecto, con tu cuenta de Earth Engine y la cuota de ese proyecto (el uso no comercial es gratuito,
con una cuota mensual de cómputo por proyecto de Google Cloud). Las exportaciones a Google Drive necesitan tu cuenta
([Cuenta de Earth Engine](Cuenta-de-Earth-Engine)). Earth Engine guarda en caché lo ya calculado:
repetir un cálculo es mucho más rápido.

### EECU y research EECUs

Earth Engine mide el cálculo en **EECU** (Earth Engine Compute Units, sus unidades de cálculo): un EECU-hora es una
hora de uno de sus procesadores. Cada proyecto no comercial tiene una cuota mensual de EECU, que se renueva el día 1 de
cada mes, a medianoche de la hora del Pacífico. MonitorEO no muestra los EECU gastados: su cuenta no era la de Earth
Engine y confundía; el consumo de tu proyecto se ve en la consola de Google Cloud.

**Con la cuenta compartida**, cada usuario tiene sus **research EECUs**: **100 EECU-h al mes**, solo para
investigación, para que nadie gaste los de todos. El proyecto de MonitorEO tiene 100.000 EECU-h al mes
(nivel Partner, desde diciembre de 2026) y guarda el 10 % (10.000) para la app de Earth Engine: si el proyecto llega a esa reserva, la cuenta compartida deja de
calcular para todos hasta el mes siguiente. Cuando gastas tus research EECUs, la cuenta compartida no calcula para ti
hasta el mes siguiente (no te da acceso, y el error lo dice; el cálculo que estaba en marcha puede seguir hasta una
hora): pasa a tu propia cuenta de Earth Engine y tu proyecto
([Cuenta de Earth Engine](Cuenta-de-Earth-Engine)). El usuario es cada instalación de
MonitorEO en un ordenador: la primera vez que usa la cuenta compartida crea un identificador al azar
(`~/.config/monitoreo/user_id`, sin ningún dato tuyo), con el que se etiquetan sus cálculos en Earth Engine. QGIS, el
asistente, R, Python, la línea de comandos y el MCP de un mismo ordenador lo comparten.

**Con tu proyecto** calculas con su cuota mensual, la del
[nivel](https://developers.google.com/earth-engine/guides/noncommercial_tiers) del proyecto: **Community**, 150 EECU-h
al mes (el de todos los proyectos no comerciales); **Contributor**, 1000 (con una cuenta de facturación, sin coste);
**Partner**, hasta 100.000 (bajo solicitud: Google decide cuánto da a cada proyecto). El nivel de un proyecto se ve en la consola de Google Cloud, en Earth Engine >
Configuración (Settings). Al agotar la cuota, Earth Engine no se para, pero calcula mucho más despacio hasta el mes
siguiente (el modo restringido).

**Modo restringido.** Cuando un proyecto ha gastado su cuota no comercial, Earth Engine lo pone en
[modo restringido](https://developers.google.com/earth-engine/guides/noncommercial_tiers#restricted_mode): calcula menos
peticiones a la vez, responde a muchas *too many requests* (HTTP 429, que las herramientas reintentan), y los cálculos
van lentos o fallan. Las herramientas lo avisan entonces: el asistente en la conversación (y su modelo te explica por
qué va lento), QGIS en la barra de mensajes, R con un `warning()`, la línea de comandos al final de cada orden que
calcula y el servidor MCP con `quota_warning` en sus respuestas (Python: `mo.quota_warning()`); también junto al error
de un cálculo que falla entonces (lo dicen las respuestas de Earth Engine a los cálculos). Si es el proyecto de la
cuenta compartida de MonitorEO, el aviso dice cómo calcular con tu propio proyecto de Google Cloud, que no espera a los
demás; la cuenta compartida sigue calculando, despacio.

Tiempos medidos en el Parque Nacional de Sierra Nevada (860 km²), la primera vez que se calcula cada cosa:

| Cálculo | Tiempo |
|---|---|
| Serie mensual de NDVI de Sentinel-2 de 2 años (24 valores, píxeles de 50 m) | ~50 s |
| Tendencias mensuales del NDVI de MODIS de 20 años (240 valores) | ~40 s |
| Comparación mensual del NDVI de MODIS de 2005-2009 con 2020-2024 | ~20 s |
| Vista previa del mapa de la mediana del NDVI de Sentinel-2 de un verano | ~1 min |
| GeoTIFF de la tendencia anual del NDVI de MODIS de 20 años (250 m) | ~10 s |

Las series muy largas sobre áreas grandes (años de datos diarios, o muchas regiones) van mejor con paso mensual o
anual, o exportadas a Google Drive.

### Condiciones de uso de la cuenta compartida

La cuenta compartida de Earth Engine y el modelo de lenguaje del asistente son **solo para las herramientas de
MonitorEO y sus usuarios**: QGIS, el asistente, R, Python, la línea de comandos, el servidor MCP, la app de campo y
[ecoser](https://github.com/monitoreo-obsnev/ecoser), la app de servicios ecosistémicos del equipo, que descarga sus
datos con el paquete de Python. No
son para otras aplicaciones, aunque estén hechas con el código de MonitorEO, que es abierto. Una aplicación basada en
MonitorEO calcula con su propio proyecto de Earth Engine y su propio modelo, o con un intermediario propio (la carpeta
`broker/` del repositorio y la variable `MONITOREO_BROKER`). Por eso:

- el paquete de Python solo usa la cuenta compartida si se le pide, con `mo.init(shared=True)`; sin proyecto ni
  `shared=True`, pide un proyecto ([Python](Python#1-conectar-con-earth-engine));
- cada herramienta de MonitorEO dice su nombre al intermediario de la cuenta compartida;
- el modelo de lenguaje de MonitorEO solo responde a los asistentes de MonitorEO (el del paquete y el de la app de
  campo), con sus herramientas.

El equipo puede bloquear una instalación o una dirección que use la cuenta compartida fuera de estas condiciones.
