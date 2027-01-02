*[English version](Earth-Engine-app)*

# App de Earth Engine

**https://ee-ugr-default-project.projects.earthengine.app/view/monitoreo**

La app de MonitorEO se usa en el navegador: no hay que instalar nada ni tener cuenta de Earth Engine, porque calcula
con el proyecto de Google Cloud de MonitorEO. Tiene casi todo lo del [plugin de QGIS](QGIS): mapas, series temporales,
tendencias, comparación de periodos y severidad de incendios, con las mismas variables, filtros y opciones (ver
[Conceptos](Conceptos)). Da los mismos resultados que el paquete de Python: el mismo cálculo en las dos herramientas
da los mismos valores (lo comprueban las pruebas del repositorio).

Se abre en inglés; el botón **Español** / **English** (arriba a la derecha del panel) cambia el idioma. Esta página cita los textos en inglés.

En un móvil, o en una ventana de menos de 800 píxeles de ancho, el panel, el mapa y los resultados ocupan todo el ancho,
uno cada vez: **Map** (encima del panel y de los resultados) muestra el mapa, **☰ Options** (en el mapa y encima de los
resultados) vuelve al panel y **Results** (en el mapa y encima del panel) muestra la última respuesta, que se abre sola
al calcular algo. Elige la región y calcula en el panel; luego mira el mapa y los resultados. En una ventana más ancha
los tres están uno al lado del otro.

## El panel

Cada grupo del panel es una **sección** plegada bajo su título: un botón **▸ Título** que la abre (**▾ Título**) y la
cierra de nuevo. Al principio solo están abiertas **Región** y **Variable y periodo**; las demás (**Filtros de
píxeles**, **Mapa**, **Superficie por clase**, **Gradientes**, **Animación**, **Serie temporal**, **Tendencias**,
**Mapa de cambios**, **Severidad de un incendio**, **Parámetros del análisis** y **Acerca de MonitorEO**) están plegadas, para que abras solo
la que quieres usar. Una sección cerrada conserva lo que pusiste en ella, y **Apply parameters** abre la sección del
análisis que fija. En **Filtros de píxeles** están los filtros de píxeles, la máscara de usos del suelo y la condición
**Solo los píxeles donde**.

De arriba abajo:

- Bajo el subtítulo, los **primeros pasos** (*First steps*): elige una región (busca un área y elígela en la lista, u
  otro tipo de región), luego la variable y su periodo, y abre **Map**, **Time series** u otro análisis y pulsa su
  botón. Debajo, la versión de MonitorEO de la app y la fecha en que se publicó, p. ej. **MonitorEO 0.3.41 ·
  publicada el 2026-11-13**.
- **Suggest a change or report an error** (Sugerir un cambio o informar de un error): muestra dos enlaces, un issue
  nuevo en GitHub (público, con una cuenta de GitHub; puedes pegar pantallazos) y el formulario anónimo (sin cuenta,
  nombre ni correo), los dos rellenos con la app y su versión.
- **Theme** (Tema): Vegetation, Water, Snow, Fire, Energy and temperature, Atmosphere, Climate, Terrain, Ecosystems o
  **All the variables**. La lista **Variable** muestra las de ese tema; la sección **Burn severity of a fire** está con
  todos los temas, abierta en **Fire** (y en **All the variables**) y plegada en los demás. La clorofila a de MODIS
  tiene dos entradas, **MODIS-Aqua/L3SMI** y **MODIS-Terra/L3SMI**, por su colección. Los temas **Earth Engine data (by its ID)** y **GEE Community Catalog**
  calculan, en lugar de una variable, cualquier imagen o colección de Earth Engine (ver
  [Datos de Earth Engine por su ID](#datos-de-earth-engine-por-su-id)).
- **Region**: un **Protected area (WDPA)** (escribe parte del nombre, con o sin tildes, **Search** y elígela; las grandes tardan unos
  segundos en cargar; **Ramsar sites only** deja solo los sitios Ramsar), una **Administrative unit** (de nivel 1 o 2 de
  FAO GAUL 2025, por su nombre y, si quieres, su país, o de nivel 3, un [municipio de España](Conceptos#municipios-de-españa)
  del IGN, por su nombre o su código del INE, con el crédito de sus datos bajo la región), la **Ecoregion** de RESOLVE 2017, el **Biome** (bioma) o la
  **Island** en la que pulses en el mapa, un **Sea or ocean (IHO)** (ver abajo), el **Map view** o un
  **Drawn polygon** (un clic por vértice y doble clic para cerrarlo). Debajo sale su superficie; mientras se busca o
  se carga la región lo dice ahí (*Searching…*, *Loading the region…*), y los resultados junto al mapa se quedan como
  están. Hasta que sale la superficie de la región elegida, los botones no calculan nada y lo dicen (*The region chosen
  is still loading, and nothing was computed…*): púlsalos otra vez entonces. Si la
  región cambia durante un cálculo, este se detiene y lo dice. El mapa encuadra la región al cargarla, y otra vez cuando los resultados se abren o se cierran a su lado (el
  mapa se estrecha o se ensancha), salvo que hayas movido o acercado el mapa entretanto. Un bioma entero
  abarca continentes, así que **Biome** se queda con su parte en la vista del mapa (*Click on the map over the biome:
  its part in the map view (a whole biome spans continents).*): la región se llama con el nombre del bioma seguido de
  `· Map view`, y el límite de la app (100 000 km², o más con MODIS o el clima: ver [Límites](#límites)) vale para esa
  parte, así que acerca el mapa si es demasiado grande. En el mar no hay bioma (*No biome at that point (the sea?).*).
  Ver [Conceptos](Conceptos#biomas).
- **Sea or ocean (IHO)** (mar u océano): una de las 101 áreas marinas de la Organización Hidrográfica Internacional,
  de Marine Regions ([océanos y mares](Conceptos#océanos-y-mares)): escribe su nombre en inglés (p. ej. `Alboran`),
  **Search** y elígelo en **Choose the sea** (cada uno con su área y su MRGID), o pulsa en el mapa sobre el mar: el
  mar de ese punto. Bajo la región sale el crédito de Marine Regions. Los océanos son lo que queda de ellos fuera de
  sus mares (el North Atlantic Ocean no tiene ni el mar del Norte ni el Mediterráneo), y el Mediterráneo entero son
  varias áreas marinas. En mar abierto solo tiene datos la clorofila a de MODIS (`Chl-a · Modis`); las demás variables
  son de tierra (Sentinel-2 y Landsat solo ven las aguas costeras), y sus resultados sobre un mar llevan un aviso. La
  mayoría de los mares son [áreas grandes](Conceptos#áreas-grandes): solo con datos de píxeles de 250 m o más, en
  píxeles de 1 a 10 km (ver [Límites](#límites)).
- **Máscara de usos del suelo** (en español en la app; *Land cover mask* en inglés), en **Filtros de píxeles**: **Quitar algunos
  usos del suelo o quedarse solo con ellos** despliega el mapa (ESA WorldCover, Dynamic World, CORINE Land Cover o MODIS
  MCD12Q1), su año (**Año del mapa**), qué hacer (**Quitar los píxeles de estos usos** o **Solo los píxeles de estos usos**) y una
  casilla por cada uso, con las clases del mapa en él (p. ej.
  *Agua (511, 512, 521, 522, 523)* en CORINE). Bajo cada uno, **Ver las clases del mapa en cada uso** lista sus clases, para
  marcar solo algunas, como *312 Coniferous forest* sin *324 Transitional woodland-shrub*; las clases marcadas son de ese
  mapa, así que con otro mapa solo quedan los usos generales marcados. Cada mapa, serie, tendencia, comparación e incendio usa solo los
  píxeles que quedan, y sus títulos dicen qué usos se quitaron o se conservaron ([Conceptos](Conceptos#máscara-de-usos-del-suelo)).
- **Variable**: variable, sensor, píxel y colección (el LSWI también con sus otros nombres, *LSWI (= NDMI, NDII)*, para el
  buscador de la lista); debajo, su nombre, unidad, fechas y fórmula. La elevación y la
  pendiente (sensor `Copernicus`) y el índice topográfico de humedad (`TWI · MERIT Hydro`, 90 m, sin unidades: ver
  [Conceptos](Conceptos#twi-índice-topográfico-de-humedad)) son capas fijas, sin fechas: el periodo, los filtros, las
  métricas, las series temporales y las tendencias salen en gris, y solo se calcula el mapa (y su GeoTIFF). El tema
  **Ecosystems** tiene las ecorregiones y los biomas de RESOLVE Ecoregions 2017 (`ECOREGION · RESOLVE` y
  `BIOME · RESOLVE`, 1 km), capas fijas **categóricas**: una nota dice que sus valores son códigos de clases, no
  cantidades (*Categorical layer: its values are class codes, not quantities. ...*). Su mapa tiene el color de cada
  clase y la leyenda de las de la región, **Area by class** da la superficie de cada una, en **Gradients** sus clases
  son zonas y **Only the pixels where** guarda o quita algunas; no tienen perfil (ver
  [Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)).
- **Period (YYYY-MM-DD)**, con dos casillas: **Only this season of each year (MM-DD)** y **Compare with another
  period**. Un día que no existe (`2025-02-30`, `2025-13-01`, una temporada `06-31`) se rechaza, *Not a valid date*
  (*Fecha no válida*), sin calcular nada, como en las demás herramientas; la temporada puede acabar el `02-29`, el 28
  en los años no bisiestos. Un periodo que acaba antes de empezar lo dice en el idioma del panel. Los gráficos de la
  serie temporal muestran el primer día de cada paso (el del CSV), sea cual sea la zona horaria del ordenador.
- **Remove pixels with**: los filtros de nubes (**clouds and shadows**), **water**, **snow** y **aerosols**. Al elegir una variable se desmarcan los que
  quitan lo que mide (agua con el NDWI, nieve con el NDSI). Con la frecuencia de nieve (SCF) y los días de nieve (SCD) son fijos: salen todos
  en gris, con nubes y agua marcados. Con una variable de Landsat que es una reflectancia (NDVI, EVI, NBR...), la
  casilla **corrección topográfica SCS+C de Landsat** (sin marcar) corrige sus imágenes del efecto del relieve, para
  comparar solanas y umbrías: ver [Corrección topográfica](Conceptos#corrección-topográfica) (Sentinel-2 ya viene
  corregido). Con una variable de Sentinel-2 o Landsat que no mide agua, la casilla **nieve también por su NDSI ≥ 0,4**
  (sin marcar; activa con el filtro de nieve) quita además los restos de nieve que no marca la banda de calidad: ver
  [Filtros por píxel](Conceptos#filtros-por-píxel). Con el NDWI o el LSWI diarios de MODIS (`MOD09GA`, `MYD09GA`), la
  casilla **solo los píxeles vistos con un ángulo cenital de visión de hasta (grados):** (marcada, 40) y sus grados: ver
  [NDWI y LSWI diarios de MODIS](Conceptos#ndwi-y-lswi-diarios-de-modis). La lista **agua:** elige qué agua se quita, en todos los análisis:
  la marcada en cada imagen (por defecto), el agua permanente del JRC Global Surface Water (la de los incendios por
  defecto; tras un incendio, las marcas confunden la ceniza oscura con agua) o ninguna.
- **Only the pixels where** (solo los píxeles donde): con **a variable is between two values**, una variable y su
  mínimo y máximo (vacío: sin límite); por ejemplo `ELEVATION · Copernicus` entre `1500` y nada, o `TWI · MERIT Hydro`
  desde `10` (los fondos de valle húmedos); con fechas, su media en el periodo. Los mapas, series, tendencias,
  comparaciones e incendios usan solo esos píxeles ([Conceptos](Conceptos#filtrar-el-área-de-estudio)). Con una capa
  categórica (`ECOREGION` o `BIOME`), en lugar del mínimo y el máximo, **is one of the classes** (es una de las clases)
  o **is none of the classes** (no es ninguna de las clases) y sus códigos (**codes, e.g. 12, 4**); **find a class by
  its name** (buscar una clase por su nombre) da los códigos de las que tienen esas palabras, y con BIOME salen debajo
  todos los biomas con sus códigos (p. ej. `12` para el mediterráneo). Un píxel se guarda si las clases guardadas
  cubren la mitad de él o más. El botón **?** junto al título explica qué hace, con ejemplos, y enlaza a
  [Filtrar el área de estudio](Conceptos#filtrar-el-área-de-estudio).
- **Map**: **Metric**, **Temporal aggregation** (**Whole period**, **Each year, then between years**...), **Layer**
  (capa: **Index**, **True colour (RGB)** o **Both**; ver [Color verdadero](#color-verdadero)), **Colour range
  (percentiles)** con **Min** y **Max** (ver [Los colores de los mapas](#los-colores-de-los-mapas)) y **Add to the
  map**.
- **Area by class**: **Classes of** (clases de) un mapa de usos del suelo (**Map and year**), de la variable cortada en
  unos valores (**Breaks**, con las opciones de **Map**) o de su tendencia (con las de **Trends**, significativa con p < 0,05 o con la tasa de falsos
  descubrimientos marcada allí o aquí; una línea dice [cuántas hectáreas daría solo el azar](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia)); **Compute the
  areas** da un gráfico de barras, las hectáreas y el % de cada clase (las de los cortes con el color que
  tiene el mapa en sus valores, como las otras herramientas), y su CSV; con **Breaks**, **A table of** (una tabla de) cada
  año, mes o 16 días las da en el tiempo, con un gráfico por clase y su primer paso, el menor, el mayor y el último, con la tendencia si son 10 años o más (ver
  [Conceptos](Conceptos#superficie-por-clase-en-el-tiempo)); con un mapa de usos del
  suelo, **Its
changes to** (sus cambios hasta) otro año (dos años distintos: al marcarlo, el primero es el año anterior al otro) da
un gráfico de cada región (una barra apilada por cada uso general del primer año, dividida según su uso en el otro año,
cada uno en su color), las hectáreas de cada par de usos generales y la superficie que cambió (cada par de clases en el
CSV). Con
  `ECOREGION` o `BIOME` como variable, **The classes of a categorical layer** (las clases de una capa categórica) da sus
  propias clases con superficie en la región, cada una con su color, y con las ecorregiones también una tabla de las
  hectáreas de cada bioma. Ver [Conceptos](Conceptos#superficie-por-clase).
- **Gradients**: **Bands of** (franjas de) una capa fija (ELEVATION por defecto) cortada en los valores escritos:
  **Statistics of each band** da un gráfico de la mediana de cada franja, los percentiles 25, 50 y 75 y la media del mapa
  (con las opciones de **Map**), y su CSV. **Draw a line and its profile**: dibuja una línea en el mapa (un clic por
  vértice, doble clic para terminarla) y obtén el mapa y la elevación a lo largo de ella. **Bands of** ofrece las
  capas fijas: la elevación, la pendiente, el TWI, las de WorldClim y también `ECOREGION` y `BIOME`, cuyas clases son
  las zonas, sin cortes (*%s by classes of %s*: los percentiles 25, 50 y 75 y la media del mapa en cada clase con
  píxeles en la región, en una tabla, y su CSV), y los mapas de usos del suelo, con su año en el lugar de los
  cortes: lo mismo para cada uno de sus usos generales. Una capa categórica como variable no tiene percentiles por franjas (su
  estadística es la clase mayoritaria, en el paquete de Python `region_stats`) ni perfil. Ver
  [Conceptos](Conceptos#gradientes-franjas-de-altitud-y-perfiles). **Statistics of the region** (estadísticas de la
  región), junto a **Statistics of each band**, da las estadísticas del mapa en toda la región, sin franjas: la media,
  la desviación típica, el coeficiente de variación (%), el mínimo, los percentiles 5, 50 y 95, el máximo y los píxeles
  con valor de cada región (como `region_stats` sin `zones` en el paquete), en una tabla y su CSV; no para una variable
  categórica.

- **Animation (timelapse)**: **A frame per** (**Year**, **Month** o **16 days**), **Metric of each frame** y **Make the
  animation**: reproduce los fotogramas en el panel de resultados, con **Same colours in every frame** (los mismos
  colores en todos los fotogramas, marcada por defecto) con los mismos en todos (del menor al mayor de los
  percentiles de todos los fotogramas, en la leyenda) o, sin marcar, cada uno con sus propios colores
  (los percentiles de **Colour range** de sus valores; su rango, junto al deslizador y en la lista de sus fechas), y la
  lista de sus fechas, y **Download the
  GIF** prepara un enlace para descargarlo (sin las fechas escritas: el GIF de las demás herramientas las lleva). Ver
  [Conceptos](Conceptos#animaciones-timelapses).
- **Suma** (**Sum**), en las listas de la métrica de las imágenes, sale solo con ET, PRECIP, PET, AET y CWD, cuya suma es
  un total (p. ej. **Step** anual y **Sum**, el total de cada año). Ver [Conceptos](Conceptos#clima-precipitación-temperatura-y-balance-de-agua).
- **Time series**: **Step**, **Metric of each step**, **Statistic of the region**, **A line per year, over the days of
  the year** (una línea por año, para comparar los años: un gráfico por cada polígono, y el año y el día del año en el
  CSV) y **Compute the time series**. Los días de nieve (SCD) salen con una barra por paso y su tabla debajo (región,
  fecha, valor, imágenes y píxeles válidos); con **Step** diario, una barra por día con imágenes: la parte de sus
  píxeles sin nubes con nieve, de 0 a 1 día. Con
  **Compare with another period** marcado, compara los dos periodos por mes, 16 días o año (con paso
  anual, el valor de cada año y la media de cada periodo); el CSV tiene la desviación típica entre años de cada uno.
  **Count images and observations** (contar imágenes y observaciones) da, antes de calcular una serie, las imágenes de
  cada paso y sus observaciones válidas tras los filtros por píxel (barras) y la fracción de la región con al menos
  una (una línea, con una región), un resumen por región, la tabla y su CSV (`image_count`; ver
  [Cuántas imágenes tiene un periodo](Conceptos#cuántas-imágenes-tiene-un-periodo)).
  - Con **A line per year, over the days of the year** marcado, **Metric between years** (métrica entre años: **A line
    per year**, o una métrica: media, mediana, mínimo, máximo, percentiles, desviación típica o coeficiente de
    variación) y **Other index (right axis)** (otro índice en el eje derecho: **None**, u otra variable del catálogo con
    fechas, p. ej. el NDVI con el NDSI) hacen en cambio el **perfil estacional**: una línea por variable sobre los días
    del año, para cada paso del año la métrica entre años de sus valores (la mediana, si solo se elige el otro índice),
    el otro índice calculado como el primero (región, periodo, temporada, paso, métricas, filtros por píxel, sin el de
    lo que mide, p. ej. la nieve del NDSI, que sigue quitando la nieve del NDVI; con la SCF, la CF o datos por ID en el
    panel, cuyos filtros quedan en gris, los marcados antes de elegirlos, o si no los suyos por defecto) en un eje a la
    derecha, cada eje del color de su línea y del mínimo al máximo de los valores de su
    variable; un gráfico por cada polígono, y el CSV del perfil (una fila por polígono, variable y
    paso del año, con `n_years`, los años con valor). Ver
    [Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables).
- Las métricas (del mapa, de cada paso y entre años) y el estadístico de la región son, para cualquier variable, la
  media, mediana, mínimo, máximo, percentiles, desviación típica y **Coeficiente de variación (%)** (100 × desviación
  típica / media; ver [Conceptos](Conceptos#desviación-típica-y-coeficiente-de-variación)); la severidad del RBR y el
  RdNBR da también su desviación típica y su coeficiente de variación.
- **Trends (Mann-Kendall and Sen)**: **Trend table** de la región y **Trend map** de una parte del
  año (**Part of the year of the map**) (pendiente de Sen, τ, Z, p-valor, valor inicial o años con datos), con el
  **Colour range** de **Map**: la pendiente y la Z, simétricas en torno a 0; τ (de −1 a 1) y el p-valor (de 0 a 0,1),
  con colores fijos. La tabla da también p (MK-AR1), el valor p corregido si cada año depende del anterior, y φ,
  cuánto depende, con un aviso si una tendencia deja de ser significativa; con el paso anual, la
  tendencia con la otra métrica de cada año, la mediana si elegiste la media o al revés, con un aviso si [cambia el resultado](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año); y, con 20 años con datos o más, si la tendencia cambia dentro del periodo
  (**cambia hacia**, y la pendiente **hasta entonces** y **desde entonces**, dibujadas en la gráfica; ver
  [Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo)). **Prueba** (*Test*): Mann-Kendall, o corregido por la
  autocorrelación de los valores anuales, MK-AR1 (el recomendado), Hamed-Rao o TFPW (ver [Conceptos](Conceptos#valores-anuales-autocorrelacionados-mk-ar1-hamed-rao-y-tfpw)). **Solo píxeles
  con tendencia significativa (p < 0,05)**, u **O los significativos con una tasa de falsos descubrimientos q =** (0,1
  por defecto): Earth Engine calcula primero el umbral p\* de Benjamini-Hochberg con los p-valores de la región, y el
  nombre de la capa lo da con los píxeles que quedan (ver
  [Conceptos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia)); los parámetros lo guardan como `fdr`.
  **Años con datos de cada píxel (mapa)** deja fuera los píxeles con menos años (vacío: 8 en un periodo largo), y un
  aviso dice cuántos (ver [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)).
  Con el paso **The year**, **Each year from its months (annual step)** (cada año a partir de sus meses) calcula cada
  año con sus anomalías mensuales, todos los meses con el mismo peso (la media de las climatologías de los meses más la
  anomalía media de los meses de ese año; un año necesita la mitad de los meses con valor), en la tabla y en cada píxel
  del mapa, para que un año con huecos en invierno o en verano no quede sesgado (`deseasonalize` en los parámetros; ver
  [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)).
  **Sin la marea (media anual; Sentinel-2 y Landsat)**, también en **Serie temporal** con el paso anual, quita el ciclo de la marea de
  los valores anuales de una marisma o un llano intermareal, si las imágenes lo muestran (`tide` en los parámetros; ver
  [Conceptos](Conceptos#mareas)). Calcula cada imagen, así que tarda más, y no es para el mapa de tendencias ni la tabla por zonas.
  **por las franjas de Gradientes** da la **Trend table** de cada franja o uso del suelo elegido en **Franjas de**, en
  **Gradientes**, y debajo si son distintas entre sí: la tendencia de la diferencia de cada año entre cada par (ver
  [Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud)).
- **Change map (LandTrendr)** (Mapa de cambios): cuándo y cuánto cambió cada píxel, a partir de un valor por año del
  periodo y la temporada (15 años o más; al menos 6). **Dirección** (descenso o aumento), **Cambio mínimo** (en la unidad
  de la variable: elígelo mirando un área sin perturbar, porque todo píxel tiene algún cambio), **De varios cambios** (el
  mayor, el más rápido o el último), **Años que dura, como mucho** (3: solo los bruscos, incendios o cortas, que un
  descenso lento del mismo píxel tapa) y **Empezado entre los años**. **Mapa de cambios** colorea los píxeles por el
  primer año de su cambio (**Consultar píxel** da las demás bandas) y da una tabla con las hectáreas de cada año, los
  cambios bruscos aparte de los graduales, y su CSV; un año como 2011-2013 es un hueco de las imágenes, y el cambio
  empezó en uno de esos años, y **≤ 1986**, que salió del primer año con datos y su inicio no se vio (con más del 20 % de
  la superficie así, un aviso da los años que elegir en **Empezado entre los años**). En un área grande las hectáreas salen de píxeles mayores que los del mapa (`breaks_map` en
  los parámetros; ver [Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr)).
- **Standardized anomalies (z)** (anomalías estandarizadas): con el **Step**, la **Metric of each step** y el
  **Statistic of the region** de **Time series**, un **Reference period** (periodo de referencia; al menos
  3 años, con dos fechas o dos años; vacío: todo el periodo; uno que empieza antes que el periodo hace que la serie empiece con él) y un **Threshold |z|** (umbral, 1,5 por defecto), **Compute the anomalies** da
  un gráfico de barras de la z de cada paso (su valor menos la media de la misma parte del año en la referencia,
  dividido por su desviación típica) con líneas en ± el umbral, un resumen de cada región, la tabla de los episodios
  (pasos seguidos más allá del umbral con el mismo signo: su inicio, fin, pasos, pico, intensidad y z media) y el CSV de
  las anomalías y de los episodios (`anomalies` en los parámetros; ver [Conceptos](Conceptos#anomalías-estandarizadas)).
  Bajo los episodios, **Map of the episode** (mapa del episodio) muestra dónde fue el episodio elegido (el de mayor intensidad primero): la anomalía estandarizada de cada píxel en sus días frente a los años de referencia; pone las fechas, la
  temporada y **Compare with** (en z) del panel (vuelve a ponerlos antes de otra serie o de otras anomalías).
- **Burn severity of a fire (dNBR, RBR or RdNBR)**: **Index**, **Sensor** y periodos **Before the fire** y **After the fire**; con **Compute the severity** da el mapa de las clases del USGS
  y la superficie de cada una con el dNBR, el mapa continuo del RBR y sus estadísticas (ver
  [Conceptos](Conceptos#rbr-relativized-burn-ratio)) o, con **RdNBR (Miller & Thode 2007 classes)**, el mapa de las
  clases de Miller y Thode (2007) (y, en la lista de capas, el RdNBR continuo debajo), las hectáreas de cada clase, la
  superficie que cambió (RdNBR ≥ 0,069), las estadísticas del RdNBR y sus referencias (ver
  [Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)). Para las clases del RdNBR, el periodo después va
  alrededor de un año tras el incendio, en la misma época que el periodo antes. Solo con el RdNBR, **Sensor** ofrece
  también **MODIS Terra (500 m)** (desde 2000) y **MODIS Aqua (500 m)** (desde julio de 2002), para incendios grandes,
  con clases aproximadas. **Metric of the images of each period** (la mediana por defecto; la media, el mínimo, el
  máximo o un percentil) y **Only this season of each year, in both periods (MM-DD)** van en los parámetros como
  `metric` y `season`.
  Con los tres índices, el resultado da las hectáreas **Without data** de cada región, que no están en las demás cifras, y un aviso
  desde el 5 % ([Conceptos](Conceptos#severidad-de-incendios-dnbr)).
  Debajo de cada resultado, **Perimeter of the burned area**: con **Compute the perimeter** dibuja el contorno de los
  polígonos quemados (desde el valor de **Burned from**, vacío para el de las clases del índice; el RBR lo necesita;
  sin los parches ni las islas de menos de **smallest** ha), da sus hectáreas, enlaces para descargarlo en GeoJSON o
  KML y **Use as the region**, que lo hace la región de los análisis siguientes (ver
  [Conceptos](Conceptos#perímetro-de-la-superficie-quemada)).
- **Recovery after a disturbance** (Recuperación tras una perturbación): **Date of the event (YYYY-MM-DD)**, **Step**,
  **Reference years** (años de referencia, 3 por defecto), **Equilibrium (relative change)** (0,05) y **Direction of the
  change** (dirección del cambio: la del primer año por defecto, o descenso o aumento cuando se conoce); con **Compute
  the recovery**, la serie de la región afectada sin su estacionalidad (STL), su tendencia, el intervalo de referencia
  y las métricas de Marcos et al. (2023), con el periodo, la temporada, la métrica, el estadístico y los filtros del
  panel. El control (opcional): **Use this region as the control** con otra región elegida, o **Control ring around
  the region** (anillo de control alrededor de la región, con **Gap (m)** y **Width (m)**), uno u otro; con él, también
  la serie del control y la diferencia afectada − control (BACI); la app avisa si al anillo le quedan menos de 30
  píxeles y propone uno más ancho, pero no puede buscar otros incendios dentro. La misma casilla del anillo está en **Time series**
  (ver [Conceptos](Conceptos#recuperación-tras-una-perturbación)). El mapa de la recuperación en cada píxel no está en
  la app. Sus parámetros (`recovery_metrics`) guardan el evento, el paso, la métrica, el estadístico, los años de
  referencia, el equilibrio y el anillo; un control elegido como otra región no se guarda (es una región dibujada).
  **Apply parameters** toma `affected` y `control` cuando la región es un GeoJSON con las dos entidades (como las da una
  receta): la afectada pasa a ser la región y la otra el control, y sus parámetros los devuelven; lista `pairs`, y
  `affected` y `control` de otro tipo de región, como no aplicados. Una región de varias partes es un área
  afectada en la app; sus parámetros avisan de que las otras herramientas necesitan `affected` (el nombre de la parte
  afectada) o una región de una parte.
- **About MonitorEO**: financiación, cómo citar (**How to cite**) y enlaces.

Los resultados salen en un panel a la derecha del mapa: la gráfica, la tabla y los botones **Download CSV** y
**Download GeoTIFF**, que preparan un enlace de descarga. El GeoTIFF va en la proyección UTM del centro de la región
(o en EPSG:6933, de igual área, si la región abarca más de 40° de longitud, como en las demás herramientas: ver
[Conceptos](Conceptos#proyección-de-los-cálculos)), con NoData -9999, y con píxeles más grandes que los de los datos si
la región es grande (de 1 a 10 km como mínimo en un [área grande](Conceptos#áreas-grandes), de más de 100 000 km²). El
botón ⤢ de una gráfica la abre en otra pestaña, desde donde se descarga como imagen.

Bajo el resultado, una línea dice de qué datos salen sus valores (*Datos: COPERNICUS/S2_SR_HARMONIZED (Harmonized
Sentinel-2 MSI, Level-2A (SR))*: las colecciones y su nivel de producto; también las de la elevación de un perfil y de
la capa de las franjas de las estadísticas de cada franja). Un periodo que termina antes de la primera imagen de los
datos, cae entre Landsat 5 y Landsat 8 o empieza después de hoy se rechaza, con sus fechas; uno que empieza antes de la
primera imagen (la reflectancia de superficie de Sentinel-2, nivel 2A, empieza el 2017-03-28) o termina después de la
última de datos que terminaron se calcula, con un aviso en naranja (⚠) encima del resultado que dice qué días no tienen
datos, también encima de «No data in that period.» (ver [Conceptos](Conceptos#las-fechas-de-los-datos)). Los de una
condición de «Only the pixels where» empiezan por «where, the condition on ...»: son de la variable de esa condición, no
del resultado. Las fechas de los datos de Earth Engine indicados por su ID no se comprueban en la app (las demás
herramientas las comprueban con el catálogo de datos de Earth Engine).

El mapa de una capa categórica (`ECOREGION`, `BIOME`) tiene el color de cada clase y, en la leyenda, sus clases en la
región con su código y su nombre (como mucho 25, y después *and N more classes*); el resultado dice cuántas hay
(*N classes in the region.*) y su GeoTIFF guarda los códigos (la clase mayoritaria en píxeles más grandes que los de
la capa).

### Cortina y fotogramas

Con **Compare with another period**, el resultado de **Add to the map** tiene **Swipe: the two periods side by side**:
el periodo de referencia a la izquierda y el otro a la derecha, en dos mapas que se mueven juntos, con los mismos
colores (de los percentiles de **Colour range** de los dos periodos, 1 y 99 por defecto; de uno solo si el otro no tiene
píxeles, y los del catálogo si ninguno los tiene; o **Min** y **Max**, si se dan) y su barra de colores en el mapa de la
izquierda. **Back to one map**, **Close** o cualquier otro resultado vuelven al mapa de la app, con su leyenda (la de la
diferencia). El resultado de **Make the animation** tiene un deslizador, **Frame on the map**, que muestra cada
fotograma en el mapa, recortado a la región (alrededor se sigue viendo el mapa de fondo).

### Color verdadero

Con **Layer** en **True colour (RGB)** (en español, **Capa** en **Color verdadero (RGB)**), **Add to the map** añade el
color verdadero de las mismas imágenes y píxeles que el mapa (sensor, periodo, temporada, filtros por píxel y **Only the
pixels where**), con las mismas **Metric**, **Temporal aggregation** y **Metric between years** (ver
[Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)): una capa cuyo nombre termina en `· True colour (RGB)`, con
las bandas roja, verde y azul estiradas juntas desde el menor percentil 2 hasta el mayor percentil 98 de las tres en la
región (o los percentiles de **Colour range**, si se cambian; no usa **Min** ni **Max**). La leyenda dice *True colour
(red, green, blue): reflectance from* mín. *to* máx. (de 0 a 0,3, con una nota, si Earth Engine no puede calcular los
percentiles), y **Download GeoTIFF of the true colour (bands red, green, blue)** da su GeoTIFF: tres bandas float32 de
reflectancia de superficie, NoData -9999. Con **Both** (Ambas), el color verdadero va debajo del índice, que lo tapa
hasta que apagas el índice o lo haces transparente en el menú **Layers** del mapa; la leyenda tiene la barra de colores
del índice y, debajo, la línea del color verdadero.

**Layer** sale en gris, en **Index**, con una nota que dice por qué, en las capas fijas, en las variables sin color
verdadero (solo lo tienen las de Sentinel-2 y Landsat y la frecuencia de nubes de MODIS), con **Compare with another
period** marcado (el mapa es la diferencia de los dos periodos) y con las métricas que no dan colores (la desviación
típica o el recuento, también entre años). El mapa de tendencias y la severidad de un incendio no tienen **Layer**.

### Consultar píxel

El botón **Query pixel** (**Consultar píxel** en español), abajo a la derecha del mapa, activa y desactiva la consulta.
Activa, un clic en el mapa no es una región: da, bajo el botón, el valor en ese punto de cada capa de los resultados que
se ven en el mapa (el índice, la tendencia con sus bandas, la comparación, la severidad de un incendio...), a la escala
de la vista del mapa, como el Inspector del Code Editor (acerca el mapa para leer el píxel de los datos); un mapa de clases da el código de la clase (su nombre está
en la leyenda). Se dejan fuera los contornos de la región, del anillo de control y de las áreas quemadas. Si se ha
calculado una serie temporal en esa región, dibuja también la serie de ese píxel con los mismos datos, fechas, paso y
métrica: el valor del píxel a la escala de esa serie (dicha bajo el gráfico), no el estadístico de la región. Mientras se
calcula un píxel, un clic en otro se ignora (la app lo dice): espera a sus valores y a su serie. Cada
clic pide esos valores a Earth Engine con tu cuenta; la serie de un píxel tarda como una serie corta. Desactiva, un clic
vuelve a elegir regiones (ecorregión, bioma, isla, mar).

### Los colores de los mapas

La rampa de colores de cada mapa (también la comparación, el mapa de tendencias, cada fotograma de la animación y el
color verdadero) se estira entre los percentiles 1 y 99 de sus propios valores en la región (ver
[Conceptos](Conceptos#colores-de-los-mapas)). En las opciones de **Map**, **Colour range (percentiles)** (en español,
**Rango de colores (percentiles)**) da otros dos percentiles, y **Min** y **Max** (opcionales), los valores del primer y
del último color (con uno solo, el otro extremo sale de su percentil; si pasa del otro extremo, un error lo dice); valen
también para **Trends** y **Animation** (*Colours: the colour range of Map.*). Por ejemplo, el NDVI del verano entre sus
percentiles 2 y 98: escribe `2` y `98` en **Colour range** y pulsa **Add to the map**; y una animación con cada
fotograma con sus propios colores: desmarca **Same colours in every frame** (marcada por defecto) y pulsa **Make the
animation**.

Bajo la barra de colores, la leyenda dice cómo se estiró, p. ej. *Colours: p2–p98 of the map over the region.*,
*Colours: symmetric around 0, up to the largest of |p1| and |p99| of the difference over the region.* o *Colours: range
given (Min and Max).*; si Earth Engine no puede calcular los percentiles, el rango del catálogo, con una nota. El color
verdadero mantiene sus percentiles 2 y 98 si no se cambian los de **Colour range**, y no usa **Min** ni **Max**; las
clases, la severidad de incendios y la τ y el p-valor de una tendencia mantienen sus colores fijos.

## Datos de Earth Engine por su ID

Los temas **Earth Engine data (by its ID)** (Datos de Earth Engine por su ID) y **GEE Community Catalog** (Catálogo de
la comunidad de GEE), en **Theme** después de **Ecosystems**, calculan cualquier imagen o colección de imágenes de Earth
Engine en lugar de una variable del catálogo, con los mismos valores que las demás herramientas (ver
[Conceptos](Conceptos#datos-de-earth-engine-por-su-id)). Con **Earth Engine data (by its ID)**, en lugar de la lista de
variables:

- **Earth Engine ID**: el ID de la imagen o de la colección, como en la página del conjunto de datos
  (`IDAHO_EPSCOR/TERRACLIMATE`), y **Read**, que pregunta a Earth Engine qué es: una imagen o una colección, sus bandas
  y su píxel. Debajo salen su título, su fuente (Earth Engine data catalog, GEE Community Catalog o Earth Engine asset),
  si es una imagen o una colección, su licencia (la del catálogo de la comunidad de GEE; la de los demás, en su página)
  y el enlace **Page of the dataset**. Si Earth Engine no puede leerlo, el error se queda en rojo debajo del ID (y en
  los resultados, salvo que hayas calculado algo después).
- **Band**: una de sus bandas, con su tamaño de píxel: las de su primera imagen. Una colección cuyas bandas cambian de una imagen a otra (Sentinel-1: `VV` y `VH`, o `HH` y `HV`) puede tener más de las que lista la app; el complemento de QGIS y las demás herramientas las listan todas (de la ficha del catálogo de datos de Earth Engine).
- **Combine bands** (combinar bandas), cuando el ID tiene más de una banda: **One band** (una banda), **Sum of the
  bands** (suma de las bandas) o **Mean of the bands** (media de las bandas) en cada píxel. Con la suma o la media,
  **Band** pasa a ser **Bands**, una casilla por banda con su tamaño de píxel: marca dos o más (si no, *Check two or
  more bands to combine them (or choose One band).*). Cada banda × escala + desplazamiento y después, en cada píxel con
  datos en todas ellas, su suma o su media, en la unidad de las bandas (12 bandas mensuales en mm suman mm), sobre los
  píxeles de la primera; una nota avisa si las bandas marcadas tienen píxeles de distinto tamaño. Ver
  [Conceptos](Conceptos#varias-bandas-su-suma-o-su-media).
- **Use as**: **Images with dates (collection)** (imágenes con fechas) o **Fixed image (image)** (imagen fija). **Read**
  propone uno; una imagen, o una colección de teselas sin fechas como un MDE, solo puede ser una imagen fija (la lista
  sale en gris).
- **Band scale**, **Band offset** y **Unit (UDUNITS)**: como dice la página del conjunto de datos (p. ej. `0.1` y
  `degC` para `bio01` de WorldClim, guardada en décimas de grado). **Read** los deja vacíos: a diferencia del
  [plugin de QGIS](QGIS#datos-de-earth-engine-por-su-id), la app no lee la ficha del catálogo de datos de Earth Engine.
  Vacíos, los valores tal como están guardados y sin unidad. La unidad se comprueba como en las demás herramientas:
  `°C` o `C` es `degC`, `unitless` es `1`, y el código de una variable (`NDVI`) no es una unidad.

La app no tiene `terrain` (la pendiente o la orientación de un MDE que se da por su ID): calcúlalas en otra herramienta,
p. ej. en [Python](Python#13-otros-datos-de-earth-engine-por-su-id) o con el
[asistente](Asistente#otros-datos-de-earth-engine).

Después, el mapa, la serie temporal, las tendencias y la comparación de periodos funcionan como con una variable, salvo:

- **Remove pixels with** sale en gris: estos datos conservan solo su propia máscara.
- Con **Fixed image (image)**, como con la elevación, el periodo, las métricas, la serie temporal y las tendencias salen
  en gris: solo el mapa y su GeoTIFF.
- **Layer** se queda en **Index** (el color verdadero es solo para las variables del catálogo), y **Only the pixels
  where** sigue: sus condiciones son variables del catálogo.
- Las bandas con clases o con bits (cubiertas del suelo, calidad) son códigos, no cantidades: su media o su mediana no
  significan nada; usa **Minimum** o **Maximum** (la app no tiene la moda).
- Las colecciones de imágenes con píxeles de 20 m o menos (como Sentinel-2 o Sentinel-1 por su ID) solo para regiones
  de hasta 5000 km², como Sentinel-2 en el catálogo ([Límites](#límites)); una imagen fija, en cualquier región de la
  app.

La app calcula con el proyecto de MonitorEO, así que lee **solo datos públicos**: el catálogo de datos de Earth Engine,
el catálogo de la comunidad de GEE y los *assets* que su dueño comparte con cualquiera. Para tus propios *assets*, usa
otra herramienta con tu cuenta (p. ej. el [plugin de QGIS](QGIS#datos-de-earth-engine-por-su-id)).

**Ejemplos.** La precipitación de TerraClimate: **Earth Engine ID** `IDAHO_EPSCOR/TERRACLIMATE`, **Read**, **Band**
`pr`, **Use as** **Images with dates (collection)**, **Unit (UDUNITS)** `mm month-1`, y **Compute the time series** con
**Step** `Monthly`: la precipitación de cada mes. La temperatura media anual de WorldClim (1960-1990):
`WORLDCLIM/V1/BIO`, **Band** `bio01`, **Fixed image (image)**, **Band scale** `0.1`, **Unit (UDUNITS)** `degC`, y
**Add to the map**. La evapotranspiración potencial de TerraClimate, suma de dos bandas: `IDAHO_EPSCOR/TERRACLIMATE`,
**Combine bands** **Sum of the bands**, **Bands** `aet` (evapotranspiración real) y `def` (déficit hídrico climático),
**Images with dates (collection)**, **Band scale** `0.1`, **Unit (UDUNITS)** `mm month-1`: el resultado se llama
*IDAHO_EPSCOR/TERRACLIMATE sum of aet, def*. Y la media de `bio05` y `bio06` de `WORLDCLIM/V1/BIO` (**Mean of the
bands**, **Fixed image (image)**, `0.1`, `degC`).

### Buscar en el catálogo de datos de Earth Engine

En el tema **Earth Engine data (by its ID)**, **Search the Earth Engine data catalog** (buscar en el catálogo) encuentra
conjuntos por palabras en inglés (en su título, ID y palabras clave): las colecciones con datos en los años del periodo y
las imágenes (capas fijas, como `WORLDCLIM/V1/BIO`) de cualquier fecha; elige uno y se lee su ID. Ver
[Conceptos](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine).

### Catálogo de la comunidad de GEE

Con el tema **GEE Community Catalog** salen dos listas más encima de **Earth Engine ID**: **Theme of the catalog**, los
temas del [catálogo de la comunidad de GEE](Conceptos#catálogo-de-la-comunidad-de-gee), y **Dataset**, los del tema, de
una copia de su índice dentro de la app. Al elegir un conjunto de datos, rellena **Earth Engine ID** y lo lee. El índice
no tiene unidades ni escalas: búscalas en la página del conjunto de datos.

Por ejemplo, **Theme of the catalog** *Elevation and Bathymetry*, **Dataset** *FABDEM (Forest And Buildings removed
Copernicus 30m DEM) · collection*, **Band** `b1`, **Use as** **Fixed image (image)** (es una colección de teselas sin
fechas), **Unit (UDUNITS)** `m`, y **Add to the map**: la elevación del suelo, sin árboles ni edificios, con píxeles de
30 m (licencia CC BY-NC-SA 4.0, solo para uso no comercial).

## Parámetros del análisis

El grupo **Parameters of the analysis (JSON)**, al final del panel, da los parámetros de un análisis en el JSON que
leen todas las herramientas de MonitorEO ([Conceptos](Conceptos#parámetros-de-un-análisis)), y los aplica:

- **Analysis** sigue al último que se ha calculado (se puede cambiar): **Show the parameters** escribe su JSON en el
  cuadro, para copiarlo (Ctrl+A, Ctrl+C) y guardarlo, compartirlo o abrirlo en QGIS, Python, R o la línea de órdenes.
  El cuadro tiene una línea: debajo sale el mismo JSON con un parámetro por línea, para leerlo y comprobarlo. Con los
  parámetros a la vista, calcular otro análisis escribe en el cuadro los del nuevo (y lo dice), para que el JSON que se
  copia sea siempre el del último resultado. **Empty the box** lo vacía.
- Pega en el cuadro un JSON (guardado por cualquier herramienta, p. ej. un `….parameters.json` escrito junto a los
  ficheros de un resultado) y pulsa **Apply parameters**: el panel toma su región, variable, fechas, filtros,
  condiciones y las opciones del análisis, y dice qué botón lo calcula. Nunca calcula por sí solo.
- Lo que no se puede aplicar queda en una lista bajo los botones, cada cosa con su razón: parámetros que la app no tiene
  (`scale`, `resolution`, `ylim`...), una variable que no está en el catálogo, una región que la app no puede usar (un
  fichero, como `{"file": ...}` de Python, R o la línea de órdenes, o un país), un valor que una lista no tiene. Un
  perímetro oficial (`effis_id`, `ems`, un `wfs` o una `url`) dice que la app no descarga perímetros y dónde calcularlo
  (QGIS, Python, R, `monitoreo run`) o que se pegue su GeoJSON. Un ángulo cenital de visión para una variable que no es
  el NDWI o el LSWI diario de MODIS, en ninguno de los dos ejes, sale también en la lista.
  Un paso o una agregación temporal de menos de un año para una variable con un valor por año (GPP, NPP, el día de
  desaparición de la nieve) sale en la lista, y el panel toma el paso anual o todo el periodo. Si el JSON es de otra versión, lo dice.
- La app calcula en pantalla: un GeoTIFF o una tabla de las otras herramientas (`download_image`, `download_trend`...)
  se aplica como su mapa (`map_layer`, `trend_map`...), y la lista lo dice.
- Los colores van también en el JSON: `percentiles`, `vmin` y `vmax` de **Colour range** en el mapa, el color verdadero,
  la comparación, el mapa de tendencias y la animación (`same_colours: false` si **Same colours in every frame** está sin marcar), que
  **Apply parameters** pone en sus casillas ([Los colores de los mapas](#los-colores-de-los-mapas)).
- La comparación de periodos en anomalías estandarizadas va en el JSON como `z: true` (la casilla **In standardized
  anomalies (z)**), con `temporal` `period` y sin `interannual`: z toma cada periodo por años y su media
  ([Conceptos](Conceptos#anomalías-estandarizadas)), así que **Apply parameters** lista como no aplicados un
  `temporal` o un `interannual` dados con ella. Con la casilla **Only the pixels significant at a false discovery rate
  q =** (bajo **In standardized anomalies (z)**, con su q) va también `fdr`: el mapa se queda solo con los píxeles cuya
  diferencia es significativa ([Conceptos](Conceptos#comparación-de-dos-periodos)), y su nombre lo dice. Con la
  casilla **Quitar la tendencia de los años de referencia** (también bajo **En anomalías estandarizadas (z)**; una
  referencia de al menos 4 años) va también `detrend: true`: el otro periodo frente a la predicción de la recta de los
  años de referencia, no su media ([Conceptos](Conceptos#comparación-de-dos-periodos)); el mapa de un episodio de las
  anomalías la deja desmarcada.

## Límites

Todos los usuarios de la app comparten la cuota mensual de cálculo del proyecto de MonitorEO, así que cada petición
tiene un tamaño máximo:

| | |
|---|---|
| Región | hasta 100 000 km² (un bioma: su parte en la vista del mapa); regiones mayores, [áreas grandes](Conceptos#áreas-grandes) de hasta 100 millones de km² (todos los océanos), solo con datos de píxeles de 250 m o más (MODIS, el clima), calculadas en píxeles de 1 a 10 km |
| Sentinel-2 | regiones de hasta 5000 km² (más grandes: Landsat o MODIS) |
| Colecciones indicadas por su ID con píxeles de 20 m o menos | regiones de hasta 5000 km², como Sentinel-2 (imágenes fijas: cualquier región) |
| Series, tendencias y comparaciones | hasta 400 pasos (p. ej. 33 años con paso mensual) |
| GeoTIFF | unos 32 MB: en regiones grandes, con píxeles más grandes (más en el color verdadero, que tiene tres bandas, que en el índice) |

Para lo que la app no hace, usa el [plugin de QGIS](QGIS) o el paquete de [Python](Python) con tu propia cuenta:
regiones de tus capas o ficheros, exportaciones a Google Drive, GeoTIFF a la resolución de los datos en regiones
grandes, recetas de variables para modelos y series más largas.

## Para los administradores

El código está en la carpeta [`gee`](https://github.com/monitoreo-obsnev/monitoreo/tree/main/gee) del repositorio:
`core.js` (el núcleo del paquete de Python en JavaScript), `ui.js` (el panel), `catalog.js` (el catálogo y los textos
del paquete) y `build.py`, que los escribe en la app. La app se publica desde el repositorio git de sus scripts en
Earth Engine, `users/monitoreo-obsnev/monitoreo` (cuenta everest@go.ugr.es, usuario de Earth Engine
`monitoreo-obsnev`). Cada push a él va también a su copia de seguridad, `users/javiermartinez/monitoreo`, cuyo
`master` pasa al mismo commit: un espejo, que guarda todas las versiones si se perdiera el repositorio de la app (su
`master` solo avanza, así que ningún push le quita una versión).

**Por qué la app va dividida.** Earth Engine rechaza cualquier archivo de un repositorio de más de 512 KiB (524.288
bytes; el tamaño del push no importa), y la app en un solo script (`monitoreo_app.js`) ocupa cerca de 1 MB. Por eso
en el repositorio la app es el script `app` (`ui.js`, unos 480 KB), el módulo `core` (`core.js`, unos 460 KB sin sus
comentarios), el módulo `recovery` (un bloque de `core.js`, unos 65 KB) y los
módulos `catalog_1`, `catalog_2`... con el catálogo (sus claves repartidas en módulos de 516.096 bytes como mucho):
`app` carga `core` con `require('users/monitoreo-obsnev/monitoreo:core')`, y `core` carga los demás módulos
del mismo modo; Earth Engine los empaqueta al publicar la app. `core.js` sigue siendo un solo archivo aquí: dos líneas de
comentario dicen dónde empieza y acaba el bloque («gee/build.py: the module recovery begins here»), y `split_core` de
`gee/build.py` lo saca al escribir los archivos. Si `core` vuelve a acercarse al límite, marca otro bloque con otro nombre
(y añade el nombre a `MODULE`): sus funciones no pueden usar `ee` ni `CATALOG`, y `split_core` dice qué más lo impide. Están en
ASCII, con los acentos como escapes `\u`, igual que `monitoreo_app.js`. `python gee/build.py --modules CARPETA` los
escribe en una carpeta, sin Earth Engine.

**Una vez**, en el ordenador que publica: abre https://earthengine.googlesource.com/new-password con la sesión de
everest@go.ugr.es y ejecuta el script que da con `~/.gitcookies-everest` en lugar de `~/.gitcookies`, y sin su línea
`git config --global http.cookiefile ...`: `~/.gitcookies` guarda la credencial de tu propia cuenta (la de la copia de
seguridad, `users/javiermartinez/monitoreo`) y sigue siendo la que git usa por defecto. `push_app.py` solo da a git la
ruta de cada archivo de cookies, y nunca lee ni muestra una cookie.

**Para publicar una versión nueva:**

1. En la pull request: `python gee/build.py --project ee-ugr-default-project` (tras cambiar `core.js`, `ui.js`,
   `catalog.json` o `about.py`; necesita Earth Engine para los nombres de las bandas). Tras cambiar solo `core.js` o
   `ui.js`, `python gee/build.py --app-only` escribe `monitoreo_app.js` con el `catalog.js` que hay, sin Earth Engine.
2. En la pull request: `EE_PROJECT=ee-ugr-default-project pytest tests/test_gee.py` (con `npm install` en `gee`):
   compara la app con el paquete de Python en los mismos casos. `tests/test_gee_modules.py`, sin Earth Engine,
   comprueba que los archivos del repositorio no pasan del límite y que, con sus módulos, dan el mismo catálogo y el
   mismo panel que `catalog.js`, `core.js` y `ui.js`.
3. Tras el merge (y la versión), en `main` (`git switch main && git pull`): `python gee/push_app.py`. Escribe los archivos en su clon del repositorio (`~/.cache/monitoreo/gee-app`), borra los
   que ya no hacen falta (un `catalog_N` antiguo), hace un commit si algo cambió
   (`MonitorEO app v<versión del complemento> (gee of monitoreo-obsnev/monitoreo <commit>)`), sube el commit al
   repositorio con `~/.gitcookies-everest` y después a la copia de seguridad con `~/.gitcookies`, y muestra la ruta de
   la app y el SHA-256 de cada archivo. Se niega si el checkout no es el `main` que tiene GitHub ahora (se lo pregunta
   a GitHub con `git ls-remote`: un `origin/main` local puede ser de antes del merge) o si `gee/` tiene cambios sin
   commit (`--allow-any` para publicar igualmente); `--dry-run` escribe y hace el commit en el clon y no sube nada.
   `--help` tiene las demás opciones (`--repo`, `--backup`, `--cookies`, `--backup-cookies`, `--cache`,
   `--replace-backup`).
4. En el Code Editor, con la cuenta del proyecto, abre el script `users/monitoreo-obsnev/monitoreo:app` y pulsa
   **Run**, antes de publicarlo: tiene que aparecer el panel, con la versión nueva y sin errores en la **Console**.
   Earth Engine rechaza código que Node, donde se ejecutan los tests, admite (la app de la v0.3.150 solo mostraba el
   mapa). Si no arranca, no la publiques.
5. **Apps** > el lápiz de **MonitorEO** > código fuente:
   **Overwrite from repository script path** `users/monitoreo-obsnev/monitoreo:app` > **UPDATE**.
   Después abre la app pública y comprueba que aparece su panel.

**La copia de seguridad nunca pierde una versión.** Antes de subir nada, `push_app.py` lee la copia de seguridad con
su propia cookie, así que una cookie que no funciona lo para antes de que cambie el repositorio de la app. El `master`
de la copia de seguridad solo avanza, a un commit que la tiene en su historia; lo único que sustituye es el README de
prueba con el que se creó. Si el repositorio de la app se perdió y se volvió a crear, vacío, su siguiente commit no
tendría padre: entonces no se sube nada, y el mensaje da el `git push` (en el clon) que restaura el repositorio desde
su copia de seguridad; después, vuelve a ejecutar `push_app.py`. `--replace-backup` sustituye la historia de la copia
de seguridad por la del repositorio (se pierden las versiones de la copia que el repositorio no tiene), solo cuando se
quiera. Si el push a la copia de seguridad falla después del push al repositorio de la app (una cookie sin permiso de
escritura), el mensaje dice que el repositorio ya tiene el commit y la copia no: renueva la cookie de la copia de
seguridad y vuelve a ejecutar `push_app.py`, que no hace ningún commit nuevo y la refleja. Otro repositorio (`--repo`,
una prueba) necesita su propio `--backup`: la copia de seguridad por defecto solo refleja
`users/monitoreo-obsnev/monitoreo`.

**La alternativa**, si no se puede usar la vía de git (sin cookie, un push rechazado): pega `monitoreo_app.js`, la app
entera en un solo script que `build.py` sigue escribiendo, en un script nuevo del Code Editor, con la cuenta del
proyecto, y en **Apps**, el lápiz de **MonitorEO** > código fuente: **Current contents of editor** > **Update**.

Los límites de la tabla están al principio de `ui.js` (`LIMITS`).
