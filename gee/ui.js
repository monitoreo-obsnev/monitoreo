/*
 * The app of MonitorEO for the Earth Engine Code Editor and Earth Engine Apps: the interface over core.js, with the
 * options of the QGIS plugin (region, variable, period, season, comparison, pixel filters, map, time series, trends,
 * burn severity). Instead of a variable of the catalog, the themes of catalog.OTHER_THEMES compute any image or
 * collection of images of Earth Engine given by its ID, or chosen in the GEE Community Catalog. The parameters of each
 * analysis are shown and applied as the JSON of every tool of MonitorEO (monitoreo.parameters). Published as an app,
 * it computes with the Cloud project of the app: whoever uses it needs no account of Earth Engine. LIMITS keep each
 * request within what a shared project can afford.
 */

(function () {
	var mo = MonitorEO;

	var LIMITS = {
		maxAreaKm2: 100000,   // the biggest region (km², all its polygons), except with coarse data (largeM)
		largeM: 250,          // data of pixels of this size (m) or bigger (MODIS, climate) take larger regions, up to
		maxLargeAreaKm2: 1e8, // this (all the oceans of the IHO), computed on pixels of 1 to 10 km (mo.defaultScale)
		s2AreaKm2: 5000,      // Sentinel-2 only for regions up to this size; bigger ones, Landsat or MODIS
		fineM: 20,            // and so the collections given by their ID with pixels of this size (m) or smaller
		maxSteps: 400,        // steps of a time series (and of the series of the trends and comparisons)
		maxDays: 2500,        // days of the yearly values without the tide
		downloadBytes: 32e6   // size of a GeoTIFF (float32): bigger regions are downloaded with bigger pixels
	};

	var T = {
		es: {
			subtitle: 'Mapas, series y tendencias de variables de satélite (Sentinel-2, Landsat y MODIS) sobre ' +
				'áreas protegidas, ecorregiones o tu propia zona. Calcula en Google Earth Engine: no necesitas cuenta.',
			language: 'English', version: 'MonitorEO %s · publicada el %s',
			region: 'Región', mode_wdpa: 'Área protegida (WDPA)', mode_ecoregion: 'Ecorregión', mode_view: 'Vista del mapa',
			mode_admin: 'Unidad administrativa', mode_island: 'Isla', adminHint: 'Nombre, p. ej. Granada',
			level1: 'Nivel 1 (regiones, provincias...)', level2: 'Nivel 2 (provincias, municipios...)',
			level3: 'Nivel 3 (municipios de España, IGN)', adminHint3: 'Nombre o código del INE, p. ej. Monachil',
			level3Help: 'Los municipios de España del Instituto Geográfico Nacional (sus unidades administrativas ' +
				'INSPIRE, CC BY 4.0 ign.es). Busca por el nombre, sin importar mayúsculas ni tildes, o por el código del ' +
				'INE (5 dígitos, p. ej. 18134).',
			countryHint: 'País (ISO3, opcional)', chooseUnit: 'Elige la unidad', noUnit: 'Ninguna unidad tiene ese texto en su nombre (las tildes no importan): prueba con otra grafía o con el otro nivel. Para una isla entera, elige el tipo de región Isla.',
			unitAtLevel3: 'Ninguna unidad de este nivel tiene ese texto en su nombre, pero sí lo tiene en España algún municipio: usa el nivel 3 (%s).',
			wholeIsland: 'Para una isla entera, elige el tipo de región Isla.',
			islandHelp: 'Pulsa en el mapa sobre la isla (de más de 1 km²).', ramsar: 'Solo sitios Ramsar',
			mode_sea: 'Mar u océano (IHO)', seaHint: 'Nombre en inglés, p. ej. Alboran', chooseSea: 'Elige el mar',
			noSea: 'Ningún mar con ese nombre: escríbelo en inglés (Alboran, Biscay, Mediterranean...).',
			seaHelp: 'Las áreas marinas de la Organización Hidrográfica Internacional (Marine Regions, CC BY 4.0): ' +
				'búscalas por su nombre en inglés o pulsa en el mapa sobre el mar. Los océanos son lo que queda fuera ' +
				'de sus mares; el mar Mediterráneo entero (Mediterranean Sea, MRGID 1905) son todas sus áreas como una. Son ' +
				'áreas grandes: píxeles de 1 a 10 km, y solo la ' +
				'clorofila de MODIS (Chl-a) tiene datos en mar abierto.',
			mode_draw: 'Polígono dibujado', search: 'Buscar', searching: 'Buscando…',
			firstSteps: 'Primeros pasos: 1) Región: busca un área y elígela en la lista (u otro tipo de región). ' +
				'2) Variable y periodo. 3) Abre Mapa, Serie temporal u otro análisis más abajo y pulsa su botón.',
			navMap: 'Mapa', navControls: '☰ Opciones', navResults: 'Resultados', searchHint: 'Nombre, p. ej. Sierra Nevada',
			coarseOutline: 'solo %s vértices, quizá un contorno aproximado', chooseArea: 'Elige el área', none: 'Ningún área protegida tiene ese texto en su nombre (las tildes no importan): prueba con otra grafía o con una parte del nombre.',
			clickHelp: 'Pulsa en el mapa sobre la ecorregión.', useView: 'Usar la vista del mapa', mode_biome: 'Bioma',
			biomeHelp: 'Pulsa en el mapa sobre el bioma: su parte en la vista del mapa (un bioma entero abarca ' +
				'continentes).', noBiome: 'Ningún bioma en ese punto (¿el mar?).',
			drawHelp: 'Dibuja un polígono en el mapa: un clic por vértice y doble clic para cerrarlo.',
			drawAgain: 'Dibujar otro', regionIs: 'Región: ', noRegion: 'Elige primero una región.',
			mapView: 'Vista del mapa', polygon: 'Polígono dibujado', loadingRegion: 'Cargando la región…',
			regionWait: 'La región elegida aún se está cargando, y no se ha calculado nada. Espera a que salgan su nombre y ' +
				'su superficie en Región, y pulsa el botón otra vez.',
			regionChanged: 'La región cambió antes de llegar el resultado, y ese cálculo se ha detenido. Pulsa el botón ' +
				'otra vez para calcular sobre la región nueva.',
			nothingHere: 'No hay nada de ese tipo en ese punto (¿el mar?): la región no cambia.',
			noSeaHere: 'Ningún mar en ese punto: la región no cambia.',
			sectionVariable: 'Variable y periodo', sectionPixels: 'Filtros de píxeles',
			theme: 'Tema', allThemes: 'Todas las variables', variable: 'Variable', period: 'Periodo (AAAA-MM-DD)', to: 'a', season: 'Solo esta temporada de cada año (MM-DD)', seasonTitle: 'temporada %s a %s',
			compare: 'Comparar con otro periodo', other: 'Otro periodo',
			zFdr: 'Solo los píxeles significativos con una tasa de falsos descubrimientos q =',
			zDetrend: 'Quitar la tendencia de los años de referencia (al menos 4): frente a la predicción de su recta',
			zDetrended: 'sin su tendencia',
			zMap: 'En anomalías estandarizadas (z): los años del otro periodo frente a la variación entre los años del ' +
				'de referencia (al menos 3)', zUnit: '(z, desviaciones típicas)',
			filters: 'Quitar píxeles con', clouds: 'nubes y sombras', water: 'agua', snow: 'nieve', aerosols: 'aerosoles',
			water_qa: 'marcados como agua en cada imagen', water_permanent: 'agua permanente (JRC Global Surface Water)',
			water_off: 'ninguno (conservar el agua)',
			landcoverHeader: 'Máscara de usos del suelo', landcoverOn: 'Quitar algunos usos del suelo o quedarse solo con ellos',
			landcoverYear: 'Año del mapa', landcoverLeaveOut: 'Quitar los píxeles de estos usos',
			landcoverKeepOnly: 'Solo los píxeles de estos usos', landcoverEach: 'Ver las clases del mapa en cada uso',
			landcoverOnly: 'solo %s',
			landcoverNote: 'Cuentan los píxeles que esos usos cubren en la mitad o más: se quitan, o son los únicos que se quedan. ' +
				'También se quitan donde el mapa no tiene ' +
				'datos (CORINE fuera de Europa). Tras un incendio, usa un mapa anterior a él. ' +
				'Qué clases de cada mapa son cada uso: manual, Conceptos.',
			noLandcover: 'Máscara de usos del suelo: marca los usos que quitar o con los que quedarse (o desmarca la máscara).',
			whereHeader: 'Solo los píxeles donde', whereOn: 'una variable está entre dos valores', between: 'entre',
			whereHelp: 'Para calcular solo en una parte de la región: los píxeles donde una variable está entre un mínimo ' +
				'y un máximo. Los mapas, series, tendencias, comparaciones e incendios usan solo esos píxeles, como si los ' +
				'demás estuvieran fuera de la región.\n' +
				'Por ejemplo, ELEVATION · Copernicus entre 1500 y nada guarda los píxeles por encima de 1.500 m; SLOPE · ' +
				'Copernicus entre nada y 20, las pendientes de menos de 20°; TWI · MERIT Hydro desde 10, los fondos de ' +
				'valle húmedos; ASPECT · Copernicus entre 315 y 45 (un mínimo mayor que el máximo cruza el norte), las ' +
				'laderas que miran al norte.\n' +
				'Una variable con fechas (NDVI, PRECIP...) es su media en el periodo de arriba, la misma para cada paso y ' +
				'para los dos periodos de una comparación. Con una capa categórica (ECOREGION, BIOME), en lugar de dos ' +
				'valores, se guardan o se quitan algunas de sus clases, por sus códigos.',
			whereManual: 'Más en el manual: Filtrar el área de estudio',
			and: 'y', whereNote: 'Mín. o máx. vacío: sin límite. Una variable con fechas es su media en el periodo, la ' +
			'misma para cada paso y para los dos periodos de una comparación.',
			badLimit: 'El límite %s no es un número.', noLimit: 'Da un mínimo, un máximo o los dos.',
			cloudScore: 'nubes de Sentinel-2 con Cloud Score+ (si no, con la clasificación SCL)',
			snowNdsi: 'nieve también por su NDSI ≥ %s (Sentinel-2, Landsat)',
			viewZenith: 'solo los píxeles vistos con un ángulo cenital de visión de hasta (grados):',
			noZenithAxes: 'ni el eje izquierdo ni el derecho pueden tener el ángulo cenital de visión: %s; %s',
			topographic: 'corrección topográfica SCS+C de Landsat (montaña: laderas al sol y a la sombra, sol bajo)',
			harmonize: 'armonizar Landsat 5 y 7 con Landsat 8 y 9 (Collection 2)',
			landsat7: 'usar también Landsat 7 después de 2003 (con franjas sin datos)',
			landsat7All: 'todas sus imágenes', landsat7Fill: 'solo en los pasos que los demás ven a medias (menos del 80 % de la región, o pocos de sus días; con la LST, hasta 2019)',
			landsat7Gap: 'solo en el hueco entre Landsat 5 y 8 (2011-11-18 a 2013-03-17)',
			minCoverage: 'Pasos que ven solo una parte de la región', minCoverageDefault: 'por defecto: menos del 80 % del mejor paso',
			minCoverageOf: 'menos del %s % de la región, sin valor', minCoverageAll: 'conservarlos todos, sin aviso de su cobertura',
			minCoverageNote: 'Por defecto, las anomalías, las tendencias, las comparaciones y la recuperación los dejan fuera, y la ' +
				'serie temporal solo avisa: su valor es el de los píxeles vistos, que pueden ser los más secos o los más verdes.',
			commonPixels: 'comparar píxeles comunes (cada píxel menos su media de la referencia)',
			filling: 'Buscando los pasos que Landsat 7 puede rellenar...',
			coverage: 'Cobertura',
			conflict: 'Ojo: el filtro de %s quita lo que mide esta variable.',
			fixedFilters: 'Filtros fijos de esta variable: no se pueden cambiar.',
			staticNote: 'Capa fija, sin fechas: solo el mapa y su GeoTIFF. El periodo, las métricas, las series ' +
				'temporales, las tendencias y la comparación de periodos no se aplican.',
			categoricalNote: 'Capa categórica: sus valores son códigos de clases, no cantidades. Su mapa tiene el color de ' +
				'cada clase y la leyenda de las de la región; Superficie por clase da la superficie de cada una; en ' +
				'Gradientes, sus clases son zonas; y «Solo los píxeles donde» guarda o quita algunas. Sin perfiles.',
			whereKeep: 'es una de las clases', whereExclude: 'no es ninguna de las clases', whereCodes: 'códigos, p. ej. 12, 4',
			whereFind: 'buscar una clase por su nombre', whereFound: 'Clases (código y nombre): %s',
			whereClassNote: 'Un píxel se guarda si las clases guardadas cubren la mitad de él o más.',
			noCodes: 'Da los códigos de las clases (búscalos por su nombre).',
			moreClasses: 'y %s clases más', classesShown: '%s clases en la región.',
			areaClassesNote: 'Las clases de la capa categórica elegida como variable (ECOREGION o BIOME, tema Ecosistemas) ' +
				'con superficie en la región; las ecorregiones con su bioma.',
			notCategorical: 'Elige una capa categórica como variable (ECOREGION o BIOME, tema Ecosistemas).',
			zoneClassTitle: '%s por clases de %s', zoneCoverTitle: '%s por usos del suelo de %s', zoneNoCategorical: 'Una capa categórica como variable no tiene ' +
				'percentiles por franjas: su estadística es la clase mayoritaria (en el paquete de Python, region_stats).',
			profileCategorical: 'Una capa categórica (sus valores son códigos de clases) no tiene perfil a lo largo de ' +
				'una línea: usa Superficie por clase.',
			scfNote: 'Frecuencia de nieve: % de las observaciones sin nubes de cada píxel con nieve o hielo. Cada imagen ' +
				'es 100 (nieve) o 0, así que su métrica es siempre la media. Corrige la sombra del relieve con la ' +
				'reflectancia TOA por encima de 1500 m; umbrales fijados en Sierra Nevada.',
			scfModisNote: 'Frecuencia de nieve de MODIS: % de las observaciones sin nubes de cada píxel con nieve o ' +
				'hielo, con su producto diario de nieve (NDSI ≥ 0,35, el umbral de la de Landsat). Cada imagen es 100 ' +
				'(nieve) o 0, así que su métrica es siempre la media.',
			scdNote: 'Días de nieve: en cada píxel, la suma de cada mes de su frecuencia de nieve × sus días (un mes sin ' +
				'imágenes toma la de los demás). Su métrica es siempre «días». Con «Todo el periodo», la media de los ' +
				'días de cada temporada o, sin temporada, de cada 12 meses. Es una estimación: mejor con más imágenes.',
			scdDailyNote: 'Cada barra diaria va de 0 a 1 día: la parte de los píxeles sin nubes con nieve ese día.',
			smodNote: 'Día de deshielo: en cada píxel, el día del año (1 = 1 de enero) de la primera imagen sin nubes y ' +
				'sin nieve tras la última con nieve, en la temporada de cada año (por defecto del 1 de enero al 31 de ' +
				'agosto), con las reglas de su frecuencia de nieve (en Landsat y Sentinel-2, con su corrección de las ' +
				'sombras del relieve; MODIS ve la nieve en sombra como al sol). Su métrica es siempre ' +
				'«día de deshielo» y su paso, el año. Un píxel sin nieve en la temporada toma su primera imagen sin ' +
				'nubes; uno cuya nieve no se va, ninguno.',
			nImages: 'Imágenes', validPixels: 'Píxeles válidos',
			cfNote: 'Frecuencia de nubes: % de las observaciones de cada píxel con nubes. Cada imagen es 100 (nube) o 0, ' +
				'así que su métrica es siempre la media.',
			map: 'Mapa', metric: 'Métrica', temporal: 'Agregación temporal', t_period: 'Todo el periodo',
			t_annual: 'Cada año y entre años', t_monthly: 'Cada mes y entre años', 't_16-day': 'Cada 16 días y entre años',
			interannual: 'Métrica entre años', addMap: 'Añadir al mapa', download: 'Descargar GeoTIFF',
			animation: 'Animación (timelapse)', animStep: 'Un fotograma por', a_annual: 'Año', a_monthly: 'Mes',
			'a_16-day': '16 días', animMetric: 'Métrica de cada fotograma', makeAnimation: 'Hacer la animación',
			animFrames: '%s fotogramas, con los mismos colores (de %s a %s): %s.',
			animNote: 'Los píxeles sin datos en un fotograma, en gris claro. El GIF con la fecha escrita en cada ' +
				'fotograma, con el paquete de Python, QGIS o el asistente (timelapse).',
			animGif: 'Descargar el GIF', animSlider: 'Fotograma en el mapa',
			doy: 'Una línea por año, sobre los días del año', dayOfYear: 'Día del año',
			doyLines: 'Una línea por año', doyOther: 'Otro índice (eje derecho)', noOther: 'Ninguno',
			ofTheYears: '%s de los años', rightAxis: 'Eje derecho',
			doyNote: 'Cada punto: %s de los valores de ese paso del año en los años del periodo (n_years en el ' +
				'CSV: los años con valor), en la mediana de sus días del año.',
			sumOther: 'con la métrica Suma, solo otra variable cuya suma es un total (ET, precipitación o balance de agua)',
			sameOther: '%s ya es la variable del eje izquierdo: elige otra para el eje derecho.',
			scalesNote: 'Calculado con píxeles de %s m (%s) y de %s m (%s).',
			catalogSearch: 'Buscar en el catálogo de Earth Engine', catalogHint: 'palabras en inglés, p. ej. snow cover',
			catalogFound: '%s conjuntos (colecciones con datos en el periodo, imágenes fijas de cualquier fecha): elige uno',
			catalogNone: 'Ninguno: prueba otras palabras en inglés.',
			swipe: 'Cortina: los dos periodos lado a lado', oneMap: 'Volver a un mapa',
			swipeNote: 'Izquierda: periodo de referencia (%s); derecha: el otro (%s). Los dos mapas se mueven juntos.',
			areas: 'Superficie por clase', areaOf: 'Superficie de cada clase de %s', areaKind: 'Clases de', k_landcover: 'Un mapa de usos del suelo',
			k_breaks: 'La variable, cortada en unos valores', k_trend: 'La tendencia de la variable',
			k_classes: 'Las clases de una capa categórica',
			areaMap: 'Mapa y año', areaBreaks: 'Cortes', breaksHint: 'p. ej. 1500, 2000 o 0,1; 0,2',
			areaStep: 'Una tabla de', ac_none: 'Todo el periodo', ac_annual: 'Cada año (o estación)', ac_monthly: 'Cada mes',
			'ac_16-day': 'Cada 16 días', areaStepNote: 'Las hectáreas de cada clase en cada paso del periodo (y de la estación), con la ' +
				'métrica de Mapa en cada paso; p. ej. el agua abierta de un embalse cada septiembre: NDWI, corte 0. En los cultivos ' +
				'inundados puede quedar por debajo de 0: usa el LSWI en las semanas de la inundación, sin el filtro de agua, junto con el NDVI.',
			areaEmpty: '%s: sin imágenes', areaEmptySeason: '%s: sin imágenes en la temporada',
			areaEmptyPixels: '%s: ningún píxel válido en sus imágenes (nubes, filtros de píxeles o máscara)', areaEmptyMore: ' y %s más',
			areaEmptyScene: ' que pasen el filtro de nubes de la escena',
			areaEmptyFill: '; la opción de Landsat 7 de los filtros de píxeles puede rellenarlo',
			areaKey: '%s: primero %s, más bajo %s, más alto %s, último %s', areaKeyNone: '%s: ningún paso con datos suficientes',
			areaFrom1: '%s desde el primero', areaFromLow: '%s desde el más bajo', areaUnsure: 'inseguro: los píxeles sin datos podrían darle la vuelta',
			areaTrend: 'tendencia %s ha por año, %s (%s; %s-%s, %s años)', areaTrendYes: 'significativa', areaTrendNo: 'no significativa',
			areaTrendUp: '; sube, aunque muchos años son iguales',
			areaTrendDown: '; baja, aunque muchos años son iguales',
			areaTrendAr1: ', pero no si cada año depende del anterior (MK-AR1, %s)',
			areaTrendUnsure: ', insegura: el % del área con datos da otra conclusión',
			areaHollow: 'Puntos huecos: el paso ve menos región que los demás (hectáreas de menos), o solo parte de sus días; no lo compares.',
			noDataHa: 'Hectáreas sin datos', oldAreaStep: 'MonitorEO %s lo guardaba, pero solo lo usaba con la tendencia: sin él, la misma tabla ' +
				'de todo el periodo', areaNoStep: 'solo con la variable cortada en unos valores (breaks) o su tendencia (trend)',
			computeAreas: 'Calcular las superficies', areaClass: 'Clase', areaPercent: '% de la superficie con clases',
			areaNote: 'Píxeles de %s m. El % es de la superficie con una clase (no cuentan los píxeles sin datos).',
			byChanceHa: 'Hectáreas esperadas por azar',
			areaTrendNote: 'Con las opciones de Tendencias (partes del año y métrica de cada año); significativa si p < 0,05 o, si se marca, con una tasa de falsos descubrimientos.',
			areaPairs: 'Superficie distinta entre cada dos mapas seguidos:', areaMaps: 'Mapas',
			areaChange: 'Sus cambios hasta', areaChanges: 'Cambios de las clases de %s de %s a %s',
			areaCaution: 'El mapa puede tomar las superficies oscuras sin vegetación (p. ej. lava reciente) por agua, árboles ' +
				'o zonas construidas: comprueba los cambios con el NDVI o el color verdadero de las mismas fechas.',
			areaChanged: '%s: cambiaron %s ha y no cambiaron %s ha (por clase del mapa).', areaFrom: 'De', areaTo: 'A',
			areaIn: 'Cubierta del suelo en %s', areaByOther: 'Hectáreas de cada cubierta del suelo de %s según su cubierta en %s',
			areaBroad: 'Por usos del suelo generales; cada par de clases, en el CSV.', badYears: 'elige dos años distintos.',
			gradients: 'Gradientes (franjas de altitud y perfiles)', zonesOf: 'Franjas de', zoneStats: 'Estadísticas de cada franja',
			zoneTitle: '%s por franjas de %s', zoneBand: 'Franja', zoneNote: 'Con las opciones de Mapa; píxeles de %s m.',
			zoneEmpty: 'Sin píxeles (los dejan fuera la máscara, las condiciones o los filtros): %s.',
			drawLine: 'Dibujar una línea y su perfil', drawLineHelp: 'Dibuja la línea en el mapa: un clic por vértice y doble clic para terminarla.',
			profileTitle: '%s a lo largo de una línea de %s km', distance: 'Distancia (km)', elevationM: 'Elevación (m)',
			profileNote: 'Tramos de %s m: la media de los píxeles que cruza cada uno. Con las opciones de Mapa.',
			areaOneYear: '%s tiene un mapa de un solo año: no hay cambios que calcular.',
			areaNoWhere: 'La máscara de usos del suelo y «Solo los píxeles donde» son para las clases de una variable ' +
				'(cortes, tendencia), no para las de un mapa de usos del suelo: desmárcalos.',
			downloadReady: 'GeoTIFF de %s m (NoData -9999): ', downloadLink: 'descargar',
			layer: 'Capa', l_index: 'Índice', l_rgb: 'Color verdadero (RGB)', l_both: 'Ambas',
			rgbNote: 'Color verdadero: la reflectancia roja, verde y azul de las mismas imágenes y píxeles que la ' +
				'variable, con la misma métrica (mínimo y máximo: los colores de la fecha en que la variable es más baja o ' +
				'más alta). Ambas: el índice sobre el color verdadero.',
			rgbStatic: 'Sin color verdadero: una capa fija, sin fechas, no tiene imágenes.',
			rgbNone: 'Sin color verdadero: solo las variables de Sentinel-2 y Landsat y la frecuencia de nubes de MODIS ' +
				'tienen imágenes con bandas roja, verde y azul.',
			rgbCompare: 'Sin color verdadero al comparar dos periodos: el mapa es su diferencia.',
			rgbMetric: 'Sin color verdadero con esta métrica: solo con la media, la mediana, el mínimo, el máximo o un ' +
				'percentil (también entre años).',
			rgbLegend: 'Color verdadero (rojo, verde, azul): reflectancia de %s a %s',
			rgbRangeNote: 'Color verdadero con la reflectancia de 0 a 0,3: Earth Engine no pudo calcular los percentiles ' +
				'de la región.',
			downloadRgb: 'Descargar GeoTIFF del color verdadero (bandas red, green, blue)',
			series: 'Serie temporal', step: 'Paso', s_daily: 'Diario (días con imágenes)', 's_16-day': '16 días',
			s_monthly: 'Mensual', s_annual: 'Anual', stepMetric: 'Métrica de cada paso', stat: 'Estadístico de la región',
			cvAxis: 'Coeficiente de variación', validAxis: 'Observaciones válidas',
			hollowNote: 'Puntos o barras huecos: datos en parte de la región (menos del 50 %, o del 80 % de su mejor paso) o de sus días.',
			partialNote: 'Rombos o barras huecos: solo una parte de los días o de las imágenes del paso; no compares su valor con el de los demás.',
			computeSeries: 'Calcular la serie temporal',
			countImages: 'Contar imágenes y observaciones',
			anomalies: 'Anomalías estandarizadas (z)', anomalyReference: 'Periodo de referencia',
			anomalyThreshold: 'Umbral |z|', computeAnomalies: 'Calcular las anomalías',
			anomalyHelp: 'La z de cada paso es su valor menos la media de la misma parte del año (mes, 16 días, año) en ' +
				'los años de referencia, dividido por su desviación típica (al menos 3 años); un episodio es una racha ' +
				'de pasos seguidos con |z| igual o mayor que el umbral del mismo signo. Sin referencia: todo el periodo.',
			anomalyTitle: 'Anomalías estandarizadas de %s, referencia %s, |z|\u00a0≥\u00a0%s',
			anomalySummary: '%s: %s pasos con z, %s bajo −%s y %s sobre %s; %s episodios (%s negativos, %s positivos).',
			anomalyNone: 'Ningún paso tiene z: la referencia necesita al menos 3 años con valor de cada parte del año.',
			episodes: 'Episodios', e_negative: 'negativo', e_positive: 'positivo',
			episodeCols: ['Región', 'Signo', 'Inicio', 'Fin', 'Pasos', 'Pico', 'Intensidad', 'z media'],
			anomalyRefNote: 'la app toma la referencia como dos fechas o dos años, sin pasar del final del periodo',
			episodeMap: 'Mapa del episodio',
			episodeMapNote: 'Dónde fue: la anomalía estandarizada de cada píxel en los días del episodio frente a los ' +
				'años de referencia (Comparar con, en z). El panel toma sus fechas, su temporada y Comparar con.',
			countStatic: 'una capa fija no tiene imágenes que contar: elige una variable con fechas',
			countTitle: 'Imágenes y observaciones válidas de %s',
			countAxis: 'Observaciones válidas por píxel con datos', countAll: 'Observaciones válidas por píxel de la región',
			countSummary: '%s: %s pasos, %s imágenes, %s pasos sin datos; observaciones por píxel: mínimo %s, mediana %s; cobertura mínima %s.',
			countHelp: 'Observaciones: la media, en los píxeles de la región con datos, de sus observaciones válidas en cada paso (tras los filtros de píxeles); de la región: en todos sus píxeles, 0 en los que no tienen ninguna; cobertura: la fracción de los píxeles de la región con al menos una. Para elegir un periodo antes de analizarlo o ver los pasos con pocas imágenes despejadas.',
			ringOn: 'Anillo de control alrededor de la región (área afectada)',
			recRing: 'Anillo de control alrededor de la región', ringGap: 'Separación (m)', ringWidth: 'Anchura (m)',
			ringHelp: 'Series del área afectada (la región), de un anillo de control desde la separación hasta la ' +
				'separación + la anchura alrededor de ella, con sus píxeles emparejados por estratos de altitud (100 m) y ' +
				'orientación (8 sectores de 45°; DEM de Copernicus): los del anillo de cada estrato se conservan al azar en la ' +
				'proporción de ese estrato en el área afectada; y de su diferencia afectada − control (BACI).',
			recRingNote: 'El anillo sustituye al control elegido con el botón: uno u otro, no los dos.',
			ringAreas: 'Área afectada: %s ha; anillo de control: %s ha, de %s a %s m de ella.',
			ringMatch: 'Píxeles de ambas entre %s y %s m de altitud.',
			ringStrata: 'Emparejados por %s estratos de altitud de %s m y %s sectores de orientación: se conserva el %s % ' +
				'del anillo y se deja fuera el %s % del área afectada.',
			ringBalance: 'Equilibrio de los píxeles (media del área afectada / del anillo, diferencia de medias ' +
				'estandarizada SMD; |SMD| > 0,25 es un desequilibrio que la diferencia afectada − control puede arrastrar): %s.',
			recPreFit: 'Antes del evento, %s: r de las anomalías %s, desviación típica de la diferencia %s, tendencia de ' +
				'la diferencia %s al año (p %s).',
			ringDoy: 'El anillo de control no es para la serie por día del año: desmarca uno de los dos.',
			ringCompare: 'El anillo de control no es para la comparación de periodos: desmarca uno de los dos.',
			ringLayer: 'Anillo de control',
			ringWider: 'El anillo de control tiene pocos píxeles a esta escala: probando anillos más anchos…',
			ringOnly: 'la app toma el anillo con su separación y anchura (gap, width), sin exclude ni within, emparejado ' +
				'por estratos de altitud y orientación',
			recovery: 'Recuperación tras una perturbación', recEvent: 'Fecha del evento (AAAA-MM-DD)',
			recReference: 'Años de referencia', recEquilibrium: 'Equilibrio (cambio relativo)',
			recDirection: 'Dirección del cambio', recDir_auto: 'la del primer año', recDir_decrease: 'descenso',
			recDir_increase: 'aumento',
			recDirectionNote: 'Fíjala cuando se conoce (el NDVI tras un incendio o una helada: descenso): por defecto es ' +
				'la de la mediana del primer año tras el evento, que unos pocos pasos extremos (un invierno con nieve) ' +
				'pueden invertir. Las notas dicen cuándo esa mediana va en sentido contrario.',
			recHelp: 'Severidad y recuperación tras un incendio, una helada, un alud... (Marcos et al. 2023): la serie ' +
				'de la variable sobre la región afectada (con el paso, la métrica, el estadístico espacial, el periodo, la ' +
				'temporada y los filtros de píxeles del panel), sin estacionalidad (STL, Cleveland et al. 1990), y su ' +
				'referencia (mediana ± MAD de los años antes del evento). El periodo tiene que empezar esos años antes ' +
				'del evento.',
			recControlUse: 'Usar esta región como control', recPartMissing: 'no es el nombre de una parte de la región (%s)', recControlClear: 'Quitar',
			recControlParams: 'el control es una región dibujada: los parámetros no la guardan (da affected y control, o ' +
				'el anillo)',
			recControlApply: 'la app toma el control como el anillo o una región que eliges en el panel',
			recManyParams: 'la app toma las %s partes de la región como un área: en las otras herramientas, da affected (el ' +
				'nombre de la parte afectada) o una región de una parte',
			recControlNone: 'Control: ninguno (opcional). Una zona sin perturbar cerca, de la misma vegetación: ' +
				'elígela como región y pulsa el botón; luego elige la región afectada.',
			recControlIs: 'Control: %s. Se calculan también su serie y la diferencia afectada − control (BACI), que ' +
				'separa el efecto de la perturbación del clima de la región.',
			recSame: 'El control es la región afectada: elige otra región como afectada, o quita el control.',
			computeRecovery: 'Calcular la recuperación', recAffected: 'afectada', recControl: 'control',
			recDifference: 'diferencia', recSeries: 'Serie', recDeseasonalized: 'sin estacionalidad',
			recTrend: 'tendencia (STL)', recFilled: 'sin datos: rellenado por interpolación', recReferenceLow: 'referencia (mediana − MAD)',
			recReferenceHigh: 'referencia (mediana + MAD)', recEventIs: 'evento %s',
			recMethod: 'Métricas de Marcos et al. (2023), Remote Sensing of Environment 286:113441 ' +
				'(doi:10.1016/j.rse.2022.113441): S95 (el impacto casi máximo del primer año, negativo ' +
				'en una bajada) y su efecto mínimo, DIT (hasta la inflexión de la tendencia), RRT (hasta ' +
				'volver a la referencia) y RET (hasta un nuevo equilibrio), en años desde el evento; recovered_pct, la ' +
				'parte de la pérdida recuperada en el último año. STL de Cleveland et al. (1990); Mann-Kendall y Sen de ' +
				'las medias anuales antes y después del evento en el CSV.',
			trends: 'Tendencias (Mann-Kendall y Sen)', parts: 'Partes del año', p_monthly: 'Meses', 'p_16-day': '16 días',
			p_annual: 'El año', yearMetric: 'Métrica de cada año', trendTable: 'Tabla de tendencias',
			trendPart: 'Parte del año del mapa', output: 'Resultado', o_slope: 'Pendiente de Sen (por año)',
			o_tau: 'τ de Kendall', o_z: 'Z de Mann-Kendall', o_p_value: 'p-valor', o_intercept: 'Valor inicial',
			o_n: 'Años con datos', significant: 'Solo píxeles con tendencia significativa (p < 0,05)',
			noneSignificant: 'Ningún píxel significativo',
			fdr: 'O los significativos con una tasa de falsos descubrimientos q =',
			fdrNote: 'Benjamini-Hochberg sobre todos los píxeles de la región: de los píxeles que salen significativos, ' +
				'se espera que una fracción q como mucho sean falsos (con p < 0,05, un 5 % de los píxeles sin ' +
				'tendencia salen significativos). Earth Engine calcula primero el umbral p* con un histograma de los ' +
				'p. Wilks (2016) recomienda q = 2·alfa, p. ej. 0,1.',
			tide: 'Sin la marea (media anual; Sentinel-2 y Landsat)',
			tideNote: 'Para marismas y llanos intermareales. Estos satélites pasan siempre a una hora parecida, así que la marea de sus ' +
				'imágenes da una vuelta cada 14,8 días, y la media de un año depende de las mareas de sus imágenes despejadas. Ese ciclo ' +
				'se ajusta a los valores diarios de todos los años y se quita de ellos, solo si también predice imágenes que no se usaron en el ajuste.',
			tideZones: 'Sin la marea no está en la tabla por zonas de esta aplicación: quita una de las dos, o usa MonitorEO en Python, R o QGIS',
			deseasonalize: 'Cada año a partir de sus meses (paso anual)',
			trendZones: 'por las franjas de Gradientes',
			trendZonesNote: 'Una tendencia por cada franja o uso del suelo de «Franjas de», en Gradientes, y si son distintas entre ' +
				'sí. Que una sea significativa y otra no, no prueba que sean distintas.',
			trendZonesNone: 'Ningún píxel de la región está en esas franjas: elige otras en Gradientes.',
			regionDifferences: 'Diferencia entre las regiones (tendencia de la diferencia de cada año)', regionPair: 'Regiones (la primera menos la segunda)',
			zoneDifferences: 'Diferencia entre las zonas (tendencia de la diferencia de cada año)', zonePair: 'Zonas (la primera menos la segunda)',
			pAdjusted: 'p corregida (Holm)', zonesProgress: 'Zona %s de %s: ', checkingMetric: 'Comprobando si la tendencia depende de la métrica de cada año…',
			deseasonalizeNote: 'El valor de cada año es la media de los meses de la climatología más la anomalía media de ' +
				'sus meses: cada mes pesa lo mismo (no pesan más los meses con más imágenes despejadas, como el verano de ' +
				'la LST). Un año necesita la mitad de los meses con valor.',
			deseasonalized: 'a partir de los meses', tideTitle: 'sin la marea (M2)',
			minYears: 'Años con datos de cada píxel (mapa)', minYearsNote: 'Los píxeles con valor en menos años quedan fuera ' +
				'del mapa de la tendencia: la pendiente de pocos años es sobre todo ruido. Vacío: 8, o la mitad de los años de ' +
				'un periodo más corto (al menos 3).',
			trendTest: 'Prueba', tt_mk: 'Mann-Kendall', 'tt_mk-ar1': 'MK-AR1 (años dependientes)',
			'tt_hamed-rao': 'Hamed-Rao (autocorrelación)',
			tt_tfpw: 'TFPW (preblanqueo)', trendTestNote: 'Si cada año depende del anterior, Mann-Kendall encuentra ' +
				'tendencias falsas de más. MK-AR1 lo corrige (la tabla da siempre su p y φ, cuánto depende un año del anterior; en el ' +
				'mapa tarda más). Hamed-Rao y TFPW no lo arreglan con pocos años.',
			trendMap: 'Mapa de tendencia', seeChart: 'Valores de cada año de',
			changes: 'Mapa de cambios (LandTrendr)', changeMap: 'Mapa de cambios',
			changesHelp: 'Cuándo cambió cada píxel, cuánto y en cuántos años (Kennedy et al. 2010, 2018): LandTrendr ajusta ' +
				'segmentos rectos al valor de cada año; un cambio es un segmento, y empieza el año después de su vértice. ' +
				'Necesita 6 años con valor, y mejor 20 o más. Elige una temporada (p. ej. 07-01 a 08-31).',
			changeDirection: 'Dirección', changeDir_decrease: 'descenso (pérdida)', changeDir_increase: 'aumento',
			changeMin: 'Cambio mínimo (en la unidad de la variable)',
			changeMinNote: 'Todo píxel tiene algún cambio, también el de su ruido: elige el mínimo mirando una zona sin ' +
				'perturbar (p. ej. 0,1 de NDVI). Vacío: cualquiera.',
			changeSort: 'De varios cambios', changeSort_greatest: 'el mayor', changeSort_fastest: 'el más rápido',
			changeSort_newest: 'el más reciente',
			changeDuration: 'Años que dura, como mucho', changeDurationNote: '3: solo los bruscos (incendios, talas), que un ' +
				'declive lento y mayor del mismo píxel puede ocultar. Vacío: cualquiera.',
			changeStart: 'Empezado entre los años', changeBoth: 'Empezado entre los años: escribe el primero y el último (AAAA), ' +
				'o ninguno',
			changeSegments: 'Segmentos como mucho', changeRecovery: 'Umbral de recuperación', changePval: 'Valor p como mucho',
			changeOptionsNote: 'Opciones de LandTrendr. Umbral de recuperación 0,25: rechaza una recuperación en menos de 4 años ' +
				'(1: la acepta en uno, como la de un matorral, cuyo incendio puede perderse o salir como un descenso lento). Valor p 0,05: con pocos años, 0,1 conserva más cambios, y más falsos.',
			changeSeason: 'El mapa de cambios necesita una temporada dentro del año natural (un valor por año)',
			changeYear: 'Primer año del cambio', changeAbrupt: 'Brusco, 3 años como mucho (ha)', changeGradual: 'Gradual, más de ' +
				'3 años (ha)', changeLegend: 'primer año del cambio de cada píxel; sin color, sin cambio',
			changeWith: 'Con cambio: %s ha, el %s % del área con modelo. Sin vértice (una recta, sin cambio): %s ha.',
			changeWhen_abrupt_ha: 'Bruscos (3 años como mucho): %s ha, sobre todo de %s.',
			changeWhen_gradual_ha: 'Graduales (más de 3 años): %s ha, sobre todo de %s.',
			changeUnseen: 'Inicio no visto: %s ha (%s %), desde el primer año con datos de sus píxeles (≤: ese año o antes); pueden haber durado más.',
			changeFromFirst: 'Inicio no visto (ha)', changeOpen: '; %s: ese año o antes, no se vio el inicio',
			changeNone: 'Ningún píxel tiene un cambio así',
			changeNote: 'Un cambio no es una perturbación: puede ser ruido o el clima. Un año como 2011-2013: las imágenes tienen ' +
				'un hueco y empezó en cualquiera de ellos. Consultar píxel da la magnitud, la duración y las demás bandas.',
			fire: 'Severidad de un incendio (dNBR, RBR o RdNBR)', sensor: 'Sensor', before: 'Antes del incendio',
			index: 'Índice', idx_dNBR: 'dNBR (clases del USGS)', idx_RBR: 'RBR (continuo, sin clases)',
			idx_RdNBR: 'RdNBR (clases de Miller y Thode 2007)',
			rbrNote: 'RBR = dNBR / (NBR antes + 1,001), con el NBR de B8A y B12 de Sentinel-2 (NIR y SWIR2 de ' +
				'Landsat), sin corrección fenológica y sin multiplicar por 1000.',
			rdnbrHint: 'Para las clases del RdNBR, un periodo después de alrededor de un año tras el incendio, en la ' +
				'misma estación que el periodo antes: las de Miller y Thode 2007 vienen de parcelas de campo medidas un ' +
				'año después del incendio.',
			modisNote: 'MODIS (500 m), solo con el RdNBR: bandas 2 y 7 de su reflectancia de superficie diaria (MOD09GA ' +
				'de Terra, desde 2000-02-24; MYD09GA de Aqua, desde 2002-07-04; Veraverbeke et al. 2010). Las clases ' +
				'del RdNBR vienen de Landsat (30 m), y un píxel de 500 m mezcla suelo quemado y sin quemar, así que su ' +
				'RdNBR es menos extremo, las hectáreas de cada clase son aproximadas y los incendios pequeños se pierden.',
			rdnbrNote: 'RdNBR = dNBR / sqrt(max(|NBR antes|; 0,001)) (Miller y Thode 2007; el 0,001 de Howe et al. ' +
				'2022), con el NBR de B8A y B12 de Sentinel-2 (NIR y SWIR2 de Landsat, bandas 2 y 7 de MODIS), en la ' +
				'escala del dNBR de MonitorEO, sin el factor 1000 del artículo (0,641 aquí es 641 allí) y sin su ' +
				'desplazamiento (el dNBR de terreno sin quemar fuera del incendio) salvo que lo dé una región de ' +
				'desplazamiento, como el dNBR y el RBR. Clases ' +
				'de su tabla 4, calibradas con Landsat TM (30 m) y parcelas de campo (índice compuesto de quema) de 14 ' +
				'incendios de Sierra Nevada (California), sobre todo en bosques de coníferas y de encinas (también ' +
				'pino piñonero y artemisa), medidas un año después ' +
				'del incendio, por lo que encajan mejor con un periodo después de alrededor de un año tras el ' +
				'incendio, en la misma estación que el periodo antes; otra vegetación puede necesitar otros umbrales. ' +
				'Sin cambios no es sin quemar: un año después del incendio la zona no se distinguía de antes.',
			after: 'Después del incendio', burn: 'Calcular la severidad',
			fireMetric: 'Métrica de las imágenes de cada periodo', fireSeason: 'Solo esta temporada de cada año, en los dos periodos (MM-DD)',
			burned: 'Superficie quemada (dNBR ≥ 0,1): %s ha', withoutData: 'Sin datos', changed: 'Superficie con cambios (RdNBR ≥ 0,069): %s ha',
			severityClasses: 'Clases de severidad', dnbrLegend: 'Severidad del incendio (dNBR, USGS)',
			rdnbrLegend: 'Severidad del incendio (RdNBR, Miller y Thode 2007)', rdnbrBar: 'RdNBR (capa bajo las clases)',
			references: 'Referencias',
			perimeter: 'Perímetro de la superficie quemada',
			perimeterHelp: 'Los polígonos de los píxeles quemados, para descargarlos o usarlos como región de otros ' +
				'análisis (p. ej. el NDVI de los años después del incendio). Quemado desde: vacío, el valor de las ' +
				'clases del índice (dNBR 0,1, RdNBR 0,069); el RBR no tiene clases. Sin los parches de menos de la ' +
				'superficie mínima, y con las islas sin quemar de menos de ella rellenas (0: todos los píxeles). ' +
				'Parches: todos, solo el mayor o solo el más cercano a un punto (el que lo contiene): el incendio solo ' +
				'en una región grande; las clases siguen siendo las de toda la región.',
			keep: 'Parches', keep_all: 'todos', keep_largest: 'el mayor', keep_nearest: 'el más cercano a (lon, lat)',
			keepPoint: 'El punto, lon, lat en grados con punto decimal, p. ej. -3.42, 37.01 (longitud -180 a 180, ' +
				'latitud -90 a 90).',
			perimeterKept: 'Se conserva: %s', keptLargest: 'la mayor mancha quemada',
			keptNearest: 'la mancha quemada más cercana al punto %s, %s (lon, lat)',
			offsetUse: 'Usar esta región como región de desplazamiento', offsetClear: 'Quitar',
			offsetNone: 'Región de desplazamiento: ninguna. Una zona sin quemar cerca del incendio, de la misma ' +
				'vegetación: elígela como región y pulsa el botón; luego elige la región del incendio.',
			offsetIs: 'Región de desplazamiento: %s. Su dNBR mediano (el cambio que no es el incendio: fenología, ' +
				'sequía, el secado de pastos) se resta del dNBR antes de las clases, el RBR y el RdNBR (Miller y Thode ' +
				'2007, Parks et al. 2014).',
			offsetValue: 'Desplazamiento del dNBR (mediana de la región de desplazamiento, restada): %s',
			offsetApply: 'la app toma la región de desplazamiento con su botón (Severidad: Usar esta región como ' +
				'región de desplazamiento)',
			paramsNoOffset: 'La región de desplazamiento (%s) no se escribe: la app no puede darla como región de ' +
				'las herramientas.',
			burnedFrom: 'Quemado desde', smallest: 'mínimo', perimeterButton: 'Calcular el perímetro',
			perimeterNumbers: 'Quemado desde y mínimo tienen que ser números (mínimo, 0 o más).',
			perimeterHa: '%s ha en %s parches', noBurned: 'Ningún píxel quemado (%s ≥ %s) en parches del mínimo.',
			perimeterLayer: 'perímetro', useRegion: 'Usar como región', burnedArea: 'Superficie quemada',
			geojson: 'Descargar GeoJSON', kml: 'Descargar KML',
			about: 'Acerca de MonitorEO', manual: 'Manual', repository: 'Código', cite: 'Cómo citar', disclaimer: 'Aviso',
			computing: 'Calculando…', progress: 'Calculando… %s de %s pasos', close: 'Cerrar', csv: 'Descargar CSV',
			query: 'Consultar píxel', queryOn: 'Consultar píxel: activo (pulsa en el mapa)',
			queryPoint: 'Píxel en %s, %s', queryNone: 'No hay capas de resultados en el mapa.',
			queryNoData: 'sin datos', queryScale: 'Valores a la escala de la vista del mapa, %s m (como el Inspector del ' +
				'Code Editor): acerca el mapa para el píxel de los datos.',
			queryBusy: 'Aún se calcula el píxel anterior: espera para pulsar en otro.',
			querySeries: 'Su serie temporal, la calculada (%s), en este píxel:', querySeriesWait: 'Calculando su serie ' +
				'temporal en este píxel…',
			chartHelp: 'El botón ⤢ de la gráfica la abre en otra pestaña, desde donde se descarga como imagen.',
			scaleNote: 'Calculado con píxeles de %s m.', dataSource: 'Datos:', manualOf: 'Qué es (manual):', date: 'Fecha', season_: 'Temporada', to_: ' a ', value: 'Valor', reference: 'Referencia',
			yearAxis: 'Año', periodMean: 'media', senLine: 'recta de Sen', changeLine: 'recta de cada parte del periodo', changesAbout: 'cambia hacia',
			senUntil: 'Sen hasta entonces', pUntil: 'p hasta entonces', senSince: 'Sen desde entonces', pSince: 'p desde entonces', orStep: 'o un escalón en', part: 'Parte del año', significantShort: 'signif.',
			yes: 'sí', no: 'no', klass: 'Clase', hectares: 'ha', dnbr: 'dNBR',
			tooBig: 'La región es demasiado grande para esta app (%s km²; máximo %s km²).',
			largeOnly: 'La región tiene %s km²: por encima de %s km², esta app solo calcula datos de píxeles de %s m o ' +
				'más (MODIS, el clima), sobre píxeles de 1 a 10 km.',
			s2TooBig: 'Sentinel-2 solo está disponible para regiones de hasta %s km² (esta tiene %s): elige Landsat o MODIS.',
			fineTooBig: '%s tiene píxeles de %s m: las colecciones de imágenes con píxeles de %s m o menos, como ' +
				'Sentinel-2, solo están disponibles para regiones de hasta %s km² (esta tiene %s).',
			tooManyDays: 'Son %s días con imágenes (máximo %s): usa un periodo o una estación más cortos.',
			tooManySteps: 'Son %s pasos (máximo %s): usa un paso más largo o un periodo más corto.',
			dailyCompare: 'Para comparar periodos o calcular tendencias, el paso no puede ser diario.',
			fewYears: 'Las tendencias necesitan un periodo de al menos dos años.',
			fewWhole: 'El periodo no tiene dos años con todas sus imágenes (los demás tienen un hueco de la colección o no están ' +
				'completos), y una tendencia necesita al menos 2, mejor 8 o más: elige un periodo más largo, o una temporada sin el hueco.',
			badDate: 'Fecha no válida: «%s». Usa AAAA-MM-DD (y MM-DD en la temporada).',
			endBeforeStart: 'Periodo %s / %s: el final es anterior al inicio.', error: 'Error: ',
			noData: 'No hay datos en ese periodo.',
			rangeNote: 'Colores con el rango del catálogo: Earth Engine no pudo calcular los percentiles del rango de ' +
				'colores en la región.',
			rangeNoteData: 'Colores de un rango fijo (de 0 a 1; de −0,1 a 0,1 para una diferencia): Earth Engine no pudo ' +
				'calcular los percentiles del rango de colores en la región.',
			colourRange: 'Rango de colores (percentiles)', rangeMin: 'Mín.', rangeMax: 'Máx.', rangeOptional: 'opcional',
			colourRangeNote: 'Cada mapa (también la comparación, el mapa de tendencias, la animación y el color ' +
				'verdadero) estira sus colores entre estos percentiles de sus propios valores en la región; Mín. y Máx., ' +
				'si se dan, son sus extremos. El color verdadero mantiene los percentiles 2 y 98 si no se cambian estos, y ' +
				'no usa Mín. ni Máx.; las clases, la severidad del fuego y la tau y el valor p de una tendencia mantienen ' +
				'sus colores fijos.',
			colourRangeSee: 'Colores: el rango de colores de Mapa.',
			sameColours: 'Los mismos colores en todos los fotogramas',
			animFramesEach: '%s fotogramas, cada uno con los colores de sus propios valores (su rango entre paréntesis): %s.',
			st_percentiles: 'Colores: p%s–p%s de %s.',
			st_symmetric: 'Colores: simétricos en torno a 0, hasta el mayor de |p%s| y |p%s| de %s.',
			st_minGiven: 'Colores: mínimo dado, máximo el p%s de %s.',
			st_maxGiven: 'Colores: máximo dado, mínimo el p%s de %s.',
			rgbNoEnds: 'el color verdadero de la app no toma mínimo ni máximo (su reflectancia): solo percentiles',
			st_minGivenSym: 'Colores: mínimo dado, el otro extremo simétrico en torno a 0, el mayor de |p%s| y |p%s| de %s.',
			st_maxGivenSym: 'Colores: máximo dado, el otro extremo simétrico en torno a 0, el mayor de |p%s| y |p%s| de %s.',
			st_given: 'Colores: rango dado (Mín. y Máx.).',
			st_log: 'Escala logarítmica.',
			st_catalog: 'Colores: rango del catálogo (Earth Engine no pudo calcular los percentiles).',
			st_rgbCatalog: 'Colores: reflectancia de 0 a 0,3 (Earth Engine no pudo calcular los percentiles).',
			st_fixed: 'Colores: rango fijo.',
			st_of_map: 'el mapa en la región', st_of_difference: 'la diferencia en la región', st_of_z: 'la z en la región',
			st_of_periods: 'los dos periodos en la región',
			st_of_frames: 'cada fotograma en la región (cada uno con su propio rango)',
			st_union: 'Colores: del menor de los percentiles %s al mayor de los percentiles %s de los fotogramas en la región ' +
				'(los mismos colores en todos los fotogramas).',
			st_unionMinGiven: 'Colores: del mínimo dado al mayor de los percentiles %s de los fotogramas en la región (los ' +
				'mismos colores en todos los fotogramas).',
			st_unionMaxGiven: 'Colores: del menor de los percentiles %s de los fotogramas en la región al máximo dado (los ' +
				'mismos colores en todos los fotogramas).',
			st_of_whole: 'el mapa de todo el periodo (los mismos colores en todos los fotogramas)',
			st_of_totals: 'la mediana de los fotogramas (los mismos colores en todos los fotogramas)',
			st_of_rgb: 'la reflectancia roja, verde y azul en la región',
			assetId: 'ID de Earth Engine', assetHint: 'p. ej. IDAHO_EPSCOR/TERRACLIMATE', read: 'Leer',
			reading: 'Leyendo el ID en Earth Engine…',
			readFirst: 'Escribe el ID de una imagen o una colección de imágenes de Earth Engine y pulsa Leer.',
			band: 'Banda', useAs: 'Usar como', use_collection: 'Imágenes con fechas (colección)',
			use_image: 'Imagen fija (imagen)', bandScale: 'Escala de la banda', bandOffset: 'Desplazamiento de la banda',
			unit: 'Unidad (UDUNITS)', unitHint: 'p. ej. mm, degC, kg m-2, 1',
			bandNote: 'Valor = valor guardado × escala + desplazamiento, en la unidad dada. Earth Engine no los da: ' +
				'búscalos en la página del conjunto de datos.',
			combine: 'Combinar bandas', combine_one: 'Una banda', combine_sum: 'Suma de las bandas',
			combine_mean: 'Media de las bandas', bands: 'Bandas',
			combineNote: 'Cada banda × escala + desplazamiento; después, en cada píxel con datos en todas ellas, su suma ' +
				'o su media, en la unidad de las bandas (12 bandas mensuales en mm suman mm), sobre los píxeles de la ' +
				'primera.',
			combineTwo: 'Marca dos o más bandas para combinarlas (o elige Una banda).',
			combineScales: 'Las bandas marcadas tienen píxeles de distinto tamaño: se combinan sobre los de la primera ' +
				'(%s m).',
			customFilters: 'Estos datos guardan su propia máscara: los filtros de píxeles de MonitorEO son para las ' +
				'variables de su catálogo.',
			datasetPage: 'Página del conjunto de datos', src_data: 'Catálogo de datos de Earth Engine',
			src_community: 'Catálogo de la comunidad de GEE', src_asset: 'Asset de Earth Engine', licence: 'Licencia',
			licenceInPage: 'licencia en su página', type_image: 'imagen', type_image_collection: 'colección',
			communityTheme: 'Tema del catálogo', dataset: 'Conjunto de datos', chooseDataset: 'Elige el conjunto de datos',
			communityNote: 'Copia del índice del Catálogo de la comunidad de GEE (gee-community-catalog.org, CC BY 4.0) ' +
				'del %s.',
			badNumber: '%s: «%s» no es un número.',
			params: 'Parámetros del análisis (JSON)', paramsAnalysis: 'Análisis', paramsShow: 'Mostrar los parámetros',
			paramsApply: 'Aplicar los parámetros', paramsHint: 'Pega aquí los parámetros de un análisis (JSON)',
			paramsHelp: 'Los parámetros de un análisis en JSON, los mismos en todas las herramientas de MonitorEO ' +
				'(paquetes de Python y R, línea de comandos, QGIS, asistente), para repetirlo o llevarlo a otra: Mostrar ' +
				'escribe en la caja los del análisis elegido (el último calculado), para copiarlos (Ctrl+A, Ctrl+C); ' +
				'Aplicar pone el panel con los pegados en ella, sin calcular, y dice cuáles no se aplican y por qué. ' +
				'Manual: App de Earth Engine.',
			paramsShown: 'Parámetros de %s: selecciona el texto de la caja y cópialo.',
			paramsClear: 'Vaciar la caja', paramsReadable: 'Los mismos, para leerlos:',
			paramsUpdated: 'Parámetros de %s, el último calculado: selecciona el texto de la caja y cópialo.',
			paramsSet: '%s (%s): pulsa «%s» para calcularlo.', paramsAlias: '%s se calcula en la app como %s.',
			paramsNotApplied: 'No aplicados:',
			paramsVersion: 'Guardados con MonitorEO %s, aplicados en la app de %s: los parámetros que cambiaron entre ' +
				'ellas están en No aplicados.',
			paramsNoRegion: 'Sin región: elige una.', paramsNoLine: 'Sin línea: dibújala (Gradientes).',
			paramsOtherSame: 'Eje derecho: %s; las demás herramientas toman la primera entrada de la colección %s, %s.',
			paramsOtherFilter: 'Eje derecho: la app calcula %s sin el filtro de %s; las demás herramientas, con los mismos ' +
				'filtros de píxeles en los dos ejes, con él.',
			notParameter: 'no es un parámetro de %s en la app de Earth Engine',
			anOutput: 'una salida: cada herramienta escribe sus propios archivos',
			noAnalysis: 'la app de Earth Engine no tiene %s: calcúlalo con monitoreo run (la línea de comandos), el paquete de Python o de R o el servidor MCP',
			notOption: 'no es una opción de la app: %s', noWidget: 'la app no tiene esa opción',
			regionFile: 'un archivo del ordenador: la app no lee archivos; dibuja el polígono o da su GeoJSON (geojson)',
			regionKind: 'una región que la app no usa: toma wdpa_id, admin1, admin2, admin3, sea, sea_at, ecoregion_at, ' +
				'island_at, bbox, boxes, geojson y biome_at dentro de un bbox (within)',
			regionOne: 'la app toma una sola unidad administrativa',
			regionPerimeter: 'un perímetro oficial (%s: EFFIS, Copernicus EMS, un WFS o un archivo de la web): la app no descarga perímetros. Calcúlalo en QGIS (Región: Área quemada (EFFIS) o Activación de Copernicus EMS), en Python o R o con monitoreo run, o pega aquí su GeoJSON (geojson)',
			lineDrawn: 'la app toma la línea dibujada en el mapa (Gradientes: Dibujar una línea y su perfil)',
			whereOne: 'la app toma una condición sobre una variable y una de usos del suelo',
			whereOwn: 'la app calcula la condición con la media en el periodo del análisis',
			onlyAlpha: 'la app toma como significativas las tendencias con p < 0,05',
			regionStats: 'Estadísticas de la región', regionStatsTitle: '%s en la región',
			regionStatsNote: 'Con las opciones de Mapa; píxeles de %s m. cv: coeficiente de variación (%%), 100 × ' +
				'desviación típica / media.',
			zoneOrRegion: 'Estadísticas de la región o de cada franja',
			zonesFixed: 'las zonas de la app son una capa fija cortada en unos valores (ELEVATION, SLOPE, TWI...) o las ' +
				'clases de una capa categórica o de un mapa de usos del suelo',
			inResults: 'se da en los resultados de la severidad (Perímetro de la superficie quemada)',
			twoPeriods: '%s compara dos periodos: burn_severity (Severidad de un incendio)',
			withDates: 'el eje derecho es una variable del catálogo con fechas',
			noDaysOfYear: '%s tiene una imagen por año: no hay valores por día del año para el eje derecho',
			noSource: 'sin variable ni ID de los datos'
		},
		en: {
			subtitle: 'Maps, time series and trends of satellite variables (Sentinel-2, Landsat and MODIS) over ' +
				'protected areas, ecoregions or your own area. Computed in Google Earth Engine: no account needed.',
			language: 'Español', version: 'MonitorEO %s · released %s',
			region: 'Region', mode_wdpa: 'Protected area (WDPA)', mode_ecoregion: 'Ecoregion', mode_view: 'Map view',
			mode_admin: 'Administrative unit', mode_island: 'Island', adminHint: 'Name, e.g. Granada',
			level1: 'Level 1 (regions, provinces...)', level2: 'Level 2 (provinces, municipalities...)',
			level3: 'Level 3 (municipalities of Spain, IGN)', adminHint3: 'Name or INE code, e.g. Monachil',
			level3Help: 'The municipalities of Spain of the Instituto Geográfico Nacional (its INSPIRE administrative ' +
				'units, CC BY 4.0 ign.es). Search by name, whatever the case and accents, or by the code of the INE (5 ' +
				'digits, e.g. 18134).',
			countryHint: 'Country (ISO3, optional)', chooseUnit: 'Choose the unit', noUnit: 'No unit has that text in its name (accents do not matter): try another spelling or the other level. For a whole island, choose the kind of region Island.',
			unitAtLevel3: 'No unit of this level has that text in its name, but a municipality of Spain has it: use level 3 (%s).',
			wholeIsland: 'For a whole island, choose the kind of region Island.',
			islandHelp: 'Click on the map over the island (of more than 1 km²).', ramsar: 'Ramsar sites only',
			mode_sea: 'Sea or ocean (IHO)', seaHint: 'Name in English, e.g. Alboran', chooseSea: 'Choose the sea',
			noSea: 'No sea with that name: write it in English (Alboran, Biscay, Mediterranean...).',
			seaHelp: 'The sea areas of the International Hydrographic Organization (Marine Regions, CC BY 4.0): search ' +
				'them by their English name or click on the map over the sea. The oceans are what is left out of their ' +
				'seas; the whole Mediterranean Sea (Mediterranean Sea, MRGID 1905) is all its areas as one. They are large ' +
				'areas: pixels of 1 to 10 km, and only the ' +
				'chlorophyll of MODIS (Chl-a) has data over the open sea.',
			mode_draw: 'Drawn polygon', search: 'Search', searching: 'Searching…',
			firstSteps: 'First steps: 1) Region: search an area and choose it in the list (or another kind of region). ' +
				'2) Variable and period. 3) Open Map, Time series or another analysis below and click its button.',
			navMap: 'Map', navControls: '☰ Options', navResults: 'Results', searchHint: 'Name, e.g. Sierra Nevada',
			coarseOutline: 'only %s vertices, maybe an approximate outline', chooseArea: 'Choose the area', none: 'No protected area has that text in its name (accents do not matter): try another spelling or a part of the name.',
			clickHelp: 'Click on the map over the ecoregion.', useView: 'Use the map view', mode_biome: 'Biome',
			biomeHelp: 'Click on the map over the biome: its part in the map view (a whole biome spans continents).',
			noBiome: 'No biome at that point (the sea?).',
			drawHelp: 'Draw a polygon on the map: a click per vertex and a double click to close it.',
			drawAgain: 'Draw another', regionIs: 'Region: ', noRegion: 'Choose a region first.',
			mapView: 'Map view', polygon: 'Drawn polygon', loadingRegion: 'Loading the region…',
			regionWait: 'The region chosen is still loading, and nothing was computed. Wait until its name and its area ' +
				'appear under Region, and press the button again.',
			regionChanged: 'The region changed before the result came, and that computation was stopped. Press the button ' +
				'again to compute over the new region.',
			nothingHere: 'Nothing of this kind at that point (the sea?): the region does not change.',
			noSeaHere: 'No sea at that point: the region does not change.',
			sectionVariable: 'Variable and period', sectionPixels: 'Pixel filters',
			theme: 'Theme', allThemes: 'All the variables', variable: 'Variable', period: 'Period (YYYY-MM-DD)', to: 'to', season: 'Only this season of each year (MM-DD)', seasonTitle: 'season %s to %s',
			compare: 'Compare with another period', other: 'Other period',
			zFdr: 'Only the pixels significant at a false discovery rate q =',
			zDetrend: 'Take out the trend of the reference years (at least 4): against the prediction of their line',
			zDetrended: 'without its trend',
			zMap: 'In standardized anomalies (z): the years of the other period against the variation between the ' +
				'years of the reference (at least 3)', zUnit: '(z, standard deviations)',
			filters: 'Remove pixels with', clouds: 'clouds and shadows', water: 'water', snow: 'snow', aerosols: 'aerosols',
			water_qa: 'flagged as water in each image', water_permanent: 'permanent water (JRC Global Surface Water)',
			water_off: 'none (keep the water)',
			landcoverHeader: 'Land cover mask', landcoverOn: 'Leave out some land covers or keep only them',
			landcoverYear: 'Year of the map', landcoverLeaveOut: 'Leave out the pixels of these land covers',
			landcoverKeepOnly: 'Only the pixels of these land covers', landcoverEach: 'Show the classes of the map in each',
			landcoverOnly: 'only %s',
			landcoverNote: 'It takes the pixels that those land covers cover in half or more: they are left out, or the only ones kept. ' +
				'Pixels are also left out where the map has ' +
				'no data (CORINE outside Europe). After a fire, use a map from before it. ' +
				'Which classes of each map are each land cover: manual, Concepts.',
			noLandcover: 'Land cover mask: check the land covers to leave out or to keep (or uncheck the mask).',
			whereHeader: 'Only the pixels where', whereOn: 'a variable is between two values', between: 'between',
			whereHelp: 'To compute over only a part of the region: the pixels where a variable is between a min and a ' +
				'max. The maps, series, trends, comparisons and fires use only those pixels, as if the others were ' +
				'outside the region.\n' +
				'For example, ELEVATION · Copernicus between 1500 and nothing keeps the pixels above 1,500 m; SLOPE · ' +
				'Copernicus between nothing and 20, the slopes under 20°; TWI · MERIT Hydro from 10, the wet valley ' +
				'bottoms; ASPECT · Copernicus between 315 and 45 (a min greater than the max goes across the north), the ' +
				'slopes that face north.\n' +
				'A variable with dates (NDVI, PRECIP...) is its mean over the period above, the same for every step and ' +
				'for both periods of a comparison. With a categorical layer (ECOREGION, BIOME), instead of two values, ' +
				'some of its classes are kept or left out, by their codes.',
			whereManual: 'More in the manual: Filtering the study area',
			and: 'and', whereNote: 'An empty min or max: no limit. A variable with dates is its mean over the period, the ' +
			'same for every step and for both periods of a comparison.',
			badLimit: 'The limit %s is not a number.', noLimit: 'Give a min, a max or both.',
			cloudScore: 'Sentinel-2 clouds with Cloud Score+ (otherwise, with the SCL classification)',
			snowNdsi: 'snow also by its NDSI ≥ %s (Sentinel-2, Landsat)',
			viewZenith: 'only the pixels seen at a view zenith angle of at most (degrees):',
			noZenithAxes: 'neither the left nor the right axis can have the view zenith angle: %s; %s',
			topographic: 'topographic correction SCS+C of Landsat (mountains: slopes in the sun and in the shade, low sun)',
			harmonize: 'harmonize Landsat 5 and 7 with Landsat 8 and 9 (Collection 2)',
			landsat7: 'also Landsat 7 after 2003 (with stripes without data)',
			landsat7All: 'all its images', landsat7Fill: 'only in the steps that the others see in part (less than 80 % of the region, or few of its days; for the LST, until 2019)',
			landsat7Gap: 'only in the gap between Landsat 5 and 8 (2011-11-18 to 2013-03-17)',
			minCoverage: 'Steps that see only part of the region', minCoverageDefault: 'default: less than 80 % of the best step',
			minCoverageOf: 'less than %s % of the region, no value', minCoverageAll: 'keep them all, without a warning of their coverage',
			minCoverageNote: 'By default the anomalies, the trends, the comparisons and the recovery leave them out, and the time ' +
				'series only warns: their value is that of the pixels seen, which may be the driest or the greenest ones.',
			commonPixels: 'compare common pixels (each pixel minus its mean of the reference)',
			filling: 'Finding the steps that Landsat 7 can fill...',
			coverage: 'Coverage',
			conflict: 'Note: the %s filter removes what this variable measures.',
			fixedFilters: 'Fixed filters of this variable: they cannot be changed.',
			staticNote: 'Fixed layer, without dates: only the map and its GeoTIFF. The period, metrics, time series, ' +
				'trends and comparison of periods do not apply.',
			categoricalNote: 'Categorical layer: its values are class codes, not quantities. Its map has the colour of ' +
				'each class and the legend of those in the region; Area by class gives the area of each one; in ' +
				'Gradients, its classes are zones; and «Only the pixels where» keeps or leaves out some. No profiles.',
			whereKeep: 'is one of the classes', whereExclude: 'is none of the classes', whereCodes: 'codes, e.g. 12, 4',
			whereFind: 'find a class by its name', whereFound: 'Classes (code and name): %s',
			whereClassNote: 'A pixel is kept when the classes kept cover half of it or more.',
			noCodes: 'Give the codes of the classes (find them by their name).',
			moreClasses: 'and %s more classes', classesShown: '%s classes in the region.',
			areaClassesNote: 'The classes of the categorical layer chosen as the variable (ECOREGION or BIOME, theme ' +
				'Ecosystems) with area in the region; the ecoregions with their biome.',
			notCategorical: 'Choose a categorical layer as the variable (ECOREGION or BIOME, theme Ecosystems).',
			zoneClassTitle: '%s by classes of %s', zoneCoverTitle: '%s by land covers of %s', zoneNoCategorical: 'A categorical layer as the variable has no ' +
				'percentiles by zones: its statistic is the majority class (in the Python package, region_stats).',
			profileCategorical: 'A categorical layer (its values are class codes) has no profile along a line: use Area ' +
				'by class.',
			scfNote: 'Snow cover frequency: % of the clear observations of each pixel with snow or ice. Each image is ' +
				'100 (snow) or 0, so its metric is always the mean. It corrects the shadow of the relief with the TOA ' +
				'reflectance above 1500 m; thresholds set in Sierra Nevada.',
			scfModisNote: 'Snow cover frequency of MODIS: % of the clear observations of each pixel with snow or ice, ' +
				'from its daily snow product (NDSI ≥ 0.35, the threshold of that of Landsat). Each image is 100 (snow) ' +
				'or 0, so its metric is always the mean.',
			scdNote: 'Snow cover days: on each pixel, the sum over the months of its snow cover frequency × their days ' +
				'(a month without images takes that of the others). Its metric is always days. With Whole period, the ' +
				'mean days of each season or, without a season, of each 12 months. An estimate: better with more images.',
			scdDailyNote: 'Each daily bar goes from 0 to 1 day: the share of the clear pixels with snow that day.',
			smodNote: 'Snow melt-out day: on each pixel, the day of the year (1 = 1 January) of the first clear image ' +
				'without snow after the last one with snow, in the season of each year (by default 1 January to 31 ' +
				'August), with the rules of its snow cover frequency (in Landsat and Sentinel-2, with its correction of ' +
				'the shadows of the relief; MODIS sees the snow in the shadow as in the sun). Its metric is always ' +
				'the melt-out day and its step the year. A pixel without snow in the season takes its first clear ' +
				'image; one whose snow does not go, none.',
			nImages: 'Images', validPixels: 'Valid pixels',
			cfNote: 'Cloud frequency: % of the observations of each pixel with clouds. Each image is 100 (cloud) or 0, ' +
				'so its metric is always the mean.',
			map: 'Map', metric: 'Metric', temporal: 'Temporal aggregation', t_period: 'Whole period',
			t_annual: 'Each year, then between years', t_monthly: 'Each month, then between years',
			't_16-day': 'Each 16 days, then between years', interannual: 'Metric between years', addMap: 'Add to the map',
			animation: 'Animation (timelapse)', animStep: 'A frame per', a_annual: 'Year', a_monthly: 'Month',
			'a_16-day': '16 days', animMetric: 'Metric of each frame', makeAnimation: 'Make the animation',
			animFrames: '%s frames, with the same colours (from %s to %s): %s.',
			animNote: 'The pixels without data in a frame, in light grey. The GIF with the date written on each frame, ' +
				'with the Python package, QGIS or the assistant (timelapse).',
			animGif: 'Download the GIF', animSlider: 'Frame on the map',
			doy: 'A line per year, over the days of the year', dayOfYear: 'Day of the year',
			doyLines: 'A line per year', doyOther: 'Other index (right axis)', noOther: 'None',
			ofTheYears: '%s of the years', rightAxis: 'Right axis',
			doyNote: 'Each point: %s of the values of that step of the year in the years of the period (n_years in ' +
				'the CSV: the years with a value), at the median of their days of the year.',
			sumOther: 'with the metric Sum, only another variable whose sum is a total (ET, precipitation or water balance)',
			sameOther: '%s is already the variable of the left axis: choose another one for the right axis.',
			scalesNote: 'Computed on pixels of %s m (%s) and of %s m (%s).',
			catalogSearch: 'Search the Earth Engine data catalog', catalogHint: 'words in English, e.g. snow cover',
			catalogFound: '%s datasets (collections with data in the period, fixed images of any date): choose one',
			catalogNone: 'None: try other words in English.',
			swipe: 'Swipe: the two periods side by side', oneMap: 'Back to one map',
			swipeNote: 'Left: reference period (%s); right: the other one (%s). Both maps move together.',
			areas: 'Area by class', areaOf: 'Area of each class of %s', areaKind: 'Classes of', k_landcover: 'A land cover map',
			k_breaks: 'The variable, cut at some values', k_trend: 'The trend of the variable',
			k_classes: 'The classes of a categorical layer',
			areaMap: 'Map and year', areaBreaks: 'Breaks', breaksHint: 'e.g. 1500, 2000 or 0,1; 0,2',
			areaStep: 'A table of', ac_none: 'The whole period', ac_annual: 'Each year (or season)', ac_monthly: 'Each month',
			'ac_16-day': 'Each 16 days', areaStepNote: 'The hectares of each class in each step of the period (and season), with the metric ' +
				'of Map in each step; e.g. the open water of a reservoir each September: NDWI, break 0. In flooded crops it ' +
				'can stay below 0: use the LSWI in the weeks of the flooding, without the water filter, together with the NDVI.',
			areaEmpty: '%s: no images', areaEmptySeason: '%s: no images in the season',
			areaEmptyPixels: '%s: no valid pixel in its images (clouds, the pixel filters or the mask)', areaEmptyMore: ' and %s more',
			areaEmptyScene: ' that pass the filter of the clouds of the scene',
			areaEmptyFill: '; the option Landsat 7 of the pixel filters may fill it',
			areaKey: '%s: first %s, lowest %s, highest %s, last %s', areaKeyNone: '%s: no step with enough data',
			areaFrom1: '%s from the first', areaFromLow: '%s from the lowest', areaUnsure: 'not sure: the pixels without data could turn it round',
			areaTrend: 'trend %s ha per year, %s (%s; %s-%s, %s years)', areaTrendYes: 'significant', areaTrendNo: 'not significant',
			areaTrendUp: '; it rises, although many years are equal',
			areaTrendDown: '; it falls, although many years are equal',
			areaTrendAr1: ', but not if each year depends on the one before (MK-AR1, %s)',
			areaTrendUnsure: ', not sure: the % of the area with data gives another conclusion',
			areaHollow: 'Hollow points: the step sees less of the region than the others (too few hectares), or only part of its days; do not compare it.',
			noDataHa: 'Hectares without data', oldAreaStep: 'MonitorEO %s saved it but used it only with the trend: without it, the same table ' +
				'of the whole period', areaNoStep: 'only with the variable cut at some values (breaks) or its trend (trend)',
			computeAreas: 'Compute the areas', areaClass: 'Class', areaPercent: '% of the area with classes',
			areaNote: 'Pixels of %s m. The % is of the area with a class (the pixels without data are not counted).',
			byChanceHa: 'Hectares expected by chance',
			areaTrendNote: 'With the options of Trends (parts of the year and metric of each year); significant if p < 0.05 or, if ticked, at a false discovery rate.',
			areaPairs: 'Area that differs between each two consecutive maps:', areaMaps: 'Maps',
			areaChange: 'Its changes to', areaChanges: 'Changes of the classes of %s from %s to %s',
			areaCaution: 'The map can take bare dark surfaces (e.g. recent lava) for water, trees or built-up areas: check ' +
				'the changes with the NDVI or the true colour of the same dates.',
			areaChanged: '%s: %s ha changed and %s ha did not (by class of the map).', areaFrom: 'From', areaTo: 'To',
			areaIn: 'Land cover in %s', areaByOther: 'Hectares of each land cover of %s by its land cover in %s',
			areaBroad: 'By broad land cover; each pair of classes, in the CSV.', badYears: 'choose two different years.',
			gradients: 'Gradients (elevation bands and profiles)', zonesOf: 'Bands of', zoneStats: 'Statistics of each band',
			zoneTitle: '%s by bands of %s', zoneBand: 'Band', zoneNote: 'With the options of Map; pixels of %s m.',
			zoneEmpty: 'Without pixels (the mask, the conditions or the filters leave none): %s.',
			drawLine: 'Draw a line and its profile', drawLineHelp: 'Draw the line on the map: a click per vertex and a double click to end it.',
			profileTitle: '%s along a line of %s km', distance: 'Distance (km)', elevationM: 'Elevation (m)',
			profileNote: 'Segments of %s m: the mean of the pixels that each one crosses. With the options of Map.',
			areaOneYear: '%s has a map of a single year: there are no changes to compute.',
			areaNoWhere: 'The land cover mask and «Only the pixels where» are for the classes of a variable (breaks, ' +
				'trend), not for those of a land cover map: uncheck them.',
			download: 'Download GeoTIFF', downloadReady: 'GeoTIFF of %s m (NoData -9999): ', downloadLink: 'download',
			layer: 'Layer', l_index: 'Index', l_rgb: 'True colour (RGB)', l_both: 'Both',
			rgbNote: 'True colour: the red, green and blue reflectance of the same images and pixels as the variable, ' +
				'with the same metric (minimum and maximum: the colours of the date when the variable is lowest or ' +
				'highest). Both: the index on top of the true colour.',
			rgbStatic: 'No true colour: a fixed layer, without dates, has no images.',
			rgbNone: 'No true colour: only the variables of Sentinel-2 and Landsat and the cloud frequency of MODIS have ' +
				'images with red, green and blue bands.',
			rgbCompare: 'No true colour when comparing two periods: the map is their difference.',
			rgbMetric: 'No true colour with this metric: only with the mean, median, minimum, maximum or a percentile ' +
				'(also between years).',
			rgbLegend: 'True colour (red, green, blue): reflectance from %s to %s',
			rgbRangeNote: 'True colour with the reflectance from 0 to 0.3: Earth Engine could not compute the ' +
				'percentiles of the region.',
			downloadRgb: 'Download GeoTIFF of the true colour (bands red, green, blue)',
			series: 'Time series', step: 'Step', s_daily: 'Daily (days with images)', 's_16-day': '16 days',
			s_monthly: 'Monthly', s_annual: 'Annual', stepMetric: 'Metric of each step', stat: 'Statistic of the region',
			cvAxis: 'Coefficient of variation', validAxis: 'Valid observations',
			hollowNote: 'Hollow points or bars: data on part of the region (under 50 %, or 80 % of its best step) or of its days.',
			partialNote: 'Hollow diamonds or bars: only a part of the days or of the images of the step; do not compare its value with the others.',
			computeSeries: 'Compute the time series',
			countImages: 'Count images and observations',
			anomalies: 'Standardized anomalies (z)', anomalyReference: 'Reference period',
			anomalyThreshold: 'Threshold |z|', computeAnomalies: 'Compute the anomalies',
			anomalyHelp: 'The z of each step is its value minus the mean of the same part of the year (month, 16 days, ' +
				'year) in the reference years, divided by their standard deviation (at least 3 years); an episode is a ' +
				'run of consecutive steps with |z| at or beyond the threshold, of the same sign. Without a reference: the ' +
				'whole period.',
			anomalyTitle: 'Standardized anomalies of %s, reference %s, |z|\u00a0≥\u00a0%s',
			anomalySummary: '%s: %s steps with z, %s below −%s and %s above %s; %s episodes (%s negative, %s positive).',
			anomalyNone: 'No step has a z: the reference needs at least 3 years with a value of each part of the year.',
			episodes: 'Episodes', e_negative: 'negative', e_positive: 'positive',
			episodeCols: ['Region', 'Sign', 'Start', 'End', 'Steps', 'Peak', 'Intensity', 'Mean z'],
			anomalyRefNote: 'the app takes the reference as two dates or two years, not after the end of the period',
			episodeMap: 'Map of the episode',
			episodeMapNote: 'Where it was: the standardized anomaly of each pixel in the days of the episode against the ' +
				'reference years (Compare with, in z). The panel takes its dates, its season and Compare with.',
			countStatic: 'a fixed layer has no images to count: choose a variable with dates',
			countTitle: 'Images and valid observations of %s',
			countAxis: 'Valid observations per pixel with data', countAll: 'Valid observations per pixel of the region',
			countSummary: '%s: %s steps, %s images, %s steps without data; observations per pixel: minimum %s, median %s; minimum coverage %s.',
			countHelp: 'Observations: the mean, over the pixels of the region with data, of their valid observations in each step (after the pixel filters); of the region: over all its pixels, 0 in those without any; coverage: the fraction of the pixels of the region with at least one. To choose a period before analysing it or to see the steps with few clear images.',
			ringOn: 'Control ring around the region (affected area)',
			recRing: 'Control ring around the region', ringGap: 'Gap (m)', ringWidth: 'Width (m)',
			ringHelp: 'Series of the affected area (the region), of a control ring from the gap to the gap + width ' +
				'around it, with its pixels matched by strata of elevation (100 m) and aspect (8 sectors of 45°; Copernicus ' +
				'DEM): those of the ring of each stratum are kept at random in the share of that stratum in the affected ' +
				'area; and of their difference affected − control (BACI).',
			recRingNote: 'The ring replaces the control chosen with the button: one or the other, not both.',
			ringAreas: 'Affected area: %s ha; control ring: %s ha, from %s to %s m from it.',
			ringMatch: 'Pixels of both between %s and %s m of elevation.',
			ringStrata: 'Matched by %s strata of elevation of %s m and %s sectors of aspect: %s % of the ring kept, and ' +
				'%s % of the affected area left out.',
			ringBalance: 'Balance of the pixels (mean of the affected area / of the ring, standardized mean difference ' +
				'SMD; an |SMD| > 0.25 is an imbalance that the difference affected − control may carry): %s.',
			recPreFit: 'Before the event, %s: r of the anomalies %s, standard deviation of the difference %s, trend of the ' +
				'difference %s per year (p %s).',
			ringDoy: 'The control ring is not for the series by day of the year: uncheck one of them.',
			ringCompare: 'The control ring is not for the comparison of periods: uncheck one of them.',
			ringLayer: 'Control ring',
			ringWider: 'The control ring has few pixels at this scale: trying wider rings…',
			ringOnly: 'the app takes the ring with its gap and width, without exclude or within, matched by strata of ' +
				'elevation and aspect',
			recovery: 'Recovery after a disturbance', recEvent: 'Date of the event (YYYY-MM-DD)',
			recReference: 'Reference years', recEquilibrium: 'Equilibrium (relative change)',
			recDirection: 'Direction of the change', recDir_auto: 'that of the first year', recDir_decrease: 'decrease',
			recDir_increase: 'increase',
			recDirectionNote: 'Set it when it is known (the NDVI after a fire or a frost: decrease): by default it is that ' +
				'of the median of the first year after the event, which a few extreme steps (a winter with snow) can ' +
				'turn. The notes say when that median goes the other way.',
			recHelp: 'Severity and recovery after a fire, a frost, an avalanche... (Marcos et al. 2023): the series of ' +
				'the variable over the affected region (with the step, metric, spatial statistic, period, season and ' +
				'pixel filters of the panel), without its seasonality (STL, Cleveland et al. 1990), and its reference ' +
				'(median ± MAD of the years before the event). The period has to start those years before the event.',
			recControlUse: 'Use this region as the control', recPartMissing: 'not the name of a part of the region (%s)', recControlClear: 'Clear',
			recControlParams: 'the control is a drawn region: the parameters do not keep it (give affected and control, ' +
				'or the ring)',
			recControlApply: 'the app takes the control as the ring or a region chosen in the panel',
			recManyParams: 'the app takes the %s parts of the region as one area: in the other tools, give affected (the ' +
				'name of the affected part) or a region of one part',
			recControlNone: 'Control: none (optional). An undisturbed area near it, of the same vegetation: choose ' +
				'it as the region and press the button; then choose the affected region.',
			recControlIs: 'Control: %s. Its series and the difference affected − control (BACI) are computed too, ' +
				'which separates the effect of the disturbance from the climate of the region.',
			recSame: 'The control is the affected region: choose another region as the affected one, or clear the ' +
				'control.',
			computeRecovery: 'Compute the recovery', recAffected: 'affected', recControl: 'control',
			recDifference: 'difference', recSeries: 'Series', recDeseasonalized: 'without seasonality',
			recTrend: 'trend (STL)', recFilled: 'no data: filled by interpolation', recReferenceLow: 'reference (median − MAD)',
			recReferenceHigh: 'reference (median + MAD)', recEventIs: 'event %s',
			recMethod: 'Metrics of Marcos et al. (2023), Remote Sensing of Environment 286:113441 ' +
				'(doi:10.1016/j.rse.2022.113441): S95 (the near-maximum impact of the first year, ' +
				'negative in a drop) and its minimum effect, DIT (to the inflection of the trend), RRT (back to the ' +
				'reference) and RET (to a new equilibrium), in years from the event; recovered_pct, the share of the ' +
				'loss recovered in the last year. STL of Cleveland et al. (1990); Mann-Kendall and Sen of the yearly ' +
				'means before and after the event in the CSV.',
			trends: 'Trends (Mann-Kendall and Sen)', parts: 'Parts of the year', p_monthly: 'Months', 'p_16-day': '16 days',
			p_annual: 'The year', yearMetric: 'Metric of each year', trendTable: 'Trend table',
			trendPart: 'Part of the year of the map', output: 'Output', o_slope: 'Sen\'s slope (per year)',
			o_tau: 'Kendall\'s τ', o_z: 'Mann-Kendall Z', o_p_value: 'p-value', o_intercept: 'Initial value',
			o_n: 'Years with data', significant: 'Only pixels with a significant trend (p < 0.05)',
			noneSignificant: 'No significant pixel',
			fdr: 'Or those significant at a false discovery rate q =',
			fdrNote: 'Benjamini-Hochberg over all the pixels of the region: of the pixels that come out significant, at ' +
				'most a share q are expected to be false (with p < 0.05, 5 % of the pixels without a trend come out ' +
				'significant). Earth Engine computes the threshold p* first, from a histogram of the p-values. ' +
				'Wilks (2016) recommends q = 2 alpha, e.g. 0.1.',
			tide: 'Without the tide (yearly mean; Sentinel-2 and Landsat)',
			tideNote: 'For salt marshes and tidal flats. These satellites pass at about the same hour, so the tide of their images goes round ' +
				'every 14.8 days, and the mean of a year depends on the tides of its clear images. That cycle is fitted to the daily ' +
				'values of all the years and taken out of them, only if it also predicts images left out of the fit.',
			tideZones: 'Without the tide is not in the table by zones of this app: uncheck one of them, or use MonitorEO in Python, R or QGIS',
			deseasonalize: 'Each year from its months (annual step)',
			trendZones: 'by the bands of Gradients',
			trendZonesNote: 'A trend for each band or land cover of «Bands of», in Gradients, and whether they differ. That one is ' +
				'significant and another is not does not prove that they differ.',
			trendZonesNone: 'No pixel of the region is in those bands: choose others in Gradients.',
			regionDifferences: 'Difference between the regions (trend of the yearly difference)', regionPair: 'Regions (the first minus the second)',
			zoneDifferences: 'Difference between the zones (trend of the yearly difference)', zonePair: 'Zones (the first minus the second)',
			pAdjusted: 'corrected p (Holm)', zonesProgress: 'Zone %s of %s: ', checkingMetric: 'Checking whether the trend depends on the metric of each year…',
			deseasonalizeNote: 'The value of each year is the mean of the months of the climatology plus the mean ' +
				'anomaly of its months: every month weighs the same (the months with more clear images, as the summer of ' +
				'the LST, do not weigh more). A year needs half of the months with a value.',
			deseasonalized: 'from the months', tideTitle: 'without the tide (M2)',
			minYears: 'Years with data of each pixel (map)', minYearsNote: 'The pixels with a value in fewer years are left ' +
				'out of the map of the trend: the slope of few years is mostly noise. Empty: 8, or half of the years of a ' +
				'shorter period (at least 3).',
			trendTest: 'Test', tt_mk: 'Mann-Kendall', 'tt_mk-ar1': 'MK-AR1 (dependent years)',
			'tt_hamed-rao': 'Hamed-Rao (autocorrelation)',
			tt_tfpw: 'TFPW (pre-whitening)', trendTestNote: 'If each year depends on the one before, Mann-Kendall finds ' +
				'false trends too often. MK-AR1 corrects it (the table always gives its p and φ, how much a year depends on the one ' +
				'before; the map takes longer). Hamed-Rao and TFPW do not mend it with few years.',
			trendMap: 'Trend map', seeChart: 'Values of each year of',
			changes: 'Change map (LandTrendr)', changeMap: 'Change map',
			changesHelp: 'When each pixel changed, how much and in how many years (Kennedy et al. 2010, 2018): LandTrendr fits ' +
				'straight segments to the value of each year; a change is a segment, and starts the year after its vertex. It ' +
				'needs 6 years with a value, and better 20 or more. Choose a season (e.g. 07-01 to 08-31).',
			changeDirection: 'Direction', changeDir_decrease: 'decrease (a loss)', changeDir_increase: 'increase',
			changeMin: 'Smallest change (in the unit of the variable)',
			changeMinNote: 'Every pixel has some change, also that of its noise: choose the smallest one from an undisturbed ' +
				'area (e.g. 0.1 of NDVI). Empty: any.',
			changeSort: 'Of several changes', changeSort_greatest: 'the greatest', changeSort_fastest: 'the fastest',
			changeSort_newest: 'the newest',
			changeDuration: 'Years that it lasts, at most', changeDurationNote: '3: only the abrupt ones (fires, fellings), ' +
				'which a slow and greater decline of the same pixel can hide. Empty: any.',
			changeStart: 'Started between the years', changeBoth: 'Started between the years: write the first and the last one ' +
				'(YYYY), or neither',
			changeSegments: 'Segments at most', changeRecovery: 'Recovery threshold', changePval: 'p-value at most',
			changeOptionsNote: 'Options of LandTrendr. Recovery threshold 0.25: it refuses a recovery in fewer than 4 years (1: ' +
				'it accepts one of a year, as that of a shrubland, whose fire can be lost or look like a slow decline). p-value 0.05: with few years, 0.1 keeps more changes, and ' +
				'more false ones.',
			changeSeason: 'The change map needs a season inside the calendar year (one value per year)',
			changeYear: 'First year of the change', changeAbrupt: 'Abrupt, 3 years at most (ha)', changeGradual: 'Gradual, more ' +
				'than 3 years (ha)', changeLegend: 'first year of the change of each pixel; without colour, no change',
			changeWith: 'With a change: %s ha, %s % of the area with a model. Without a vertex (a straight line, no change): %s ha.',
			changeWhen_abrupt_ha: 'Abrupt (3 years at most): %s ha, most from %s.',
			changeWhen_gradual_ha: 'Gradual (more than 3 years): %s ha, most from %s.',
			changeUnseen: 'Start not seen: %s ha (%s %), from the first year with data of their pixels (≤: that year or before); they may have lasted longer.',
			changeFromFirst: 'Start not seen (ha)', changeOpen: '; %s: that year or before, the start was not seen',
			changeNone: 'No pixel has such a change',
			changeNote: 'A change is not a disturbance: it can be noise or the weather. A year such as 2011-2013: the images have a ' +
				'gap, and it started in any of them. Query pixel gives the magnitude, the duration and the other bands.',
			fire: 'Burn severity of a fire (dNBR, RBR or RdNBR)', sensor: 'Sensor', before: 'Before the fire',
			after: 'After the fire',
			fireMetric: 'Metric of the images of each period', fireSeason: 'Only this season of each year, in both periods (MM-DD)',
			index: 'Index', idx_dNBR: 'dNBR (USGS classes)', idx_RBR: 'RBR (continuous, no classes)',
			idx_RdNBR: 'RdNBR (Miller & Thode 2007 classes)',
			rbrNote: 'RBR = dNBR / (NBR before + 1.001), with the NBR of B8A and B12 of Sentinel-2 (NIR and SWIR2 of ' +
				'Landsat), without phenological correction and without the factor 1000.',
			rdnbrHint: 'For the classes of the RdNBR, a period after about one year after the fire, in the same season ' +
				'as the period before it: those of Miller & Thode 2007 come from field plots measured one year after ' +
				'the fire.',
			modisNote: 'MODIS (500 m), only with the RdNBR: bands 2 and 7 of its daily surface reflectance (MOD09GA of ' +
				'Terra, since 2000-02-24; MYD09GA of Aqua, since 2002-07-04; Veraverbeke et al. 2010). The classes of ' +
				'the RdNBR come from Landsat (30 m), and a pixel of 500 m mixes burned and unburned land, so its RdNBR ' +
				'is less extreme, the hectares of each class are approximate and small fires are missed.',
			rdnbrNote: 'RdNBR = dNBR / sqrt(max(|NBR before|, 0.001)) (Miller & Thode 2007; the 0.001 of Howe et al. ' +
				'2022), with the NBR of B8A and B12 of Sentinel-2 (NIR and SWIR2 of Landsat, bands 2 and 7 of MODIS), on ' +
				'the scale of the dNBR of MonitorEO, without the factor 1000 of the article (0.641 here is 641 there) ' +
				'and without its offset (the dNBR of unburned land outside the fire) unless an offset region gives it, ' +
				'as the dNBR and the RBR. ' +
				'Classes of its Table 4, calibrated with Landsat TM (30 m) and field plots (composite burn index) of 14 ' +
				'fires of the Sierra Nevada of California, mostly in conifer and live oak forests (also pinyon pine and ' +
				'sagebrush), measured one year after the fire, ' +
				'so they fit best a period after about one year after the fire, in the same season as the period ' +
				'before; other vegetation may need other thresholds. Unchanged is not unburned: one year after the ' +
				'fire the area could not be told from before it.',
			burn: 'Compute the severity', burned: 'Burned area (dNBR ≥ 0.1): %s ha', withoutData: 'Without data',
			changed: 'Changed area (RdNBR ≥ 0.069): %s ha', severityClasses: 'Severity classes',
			dnbrLegend: 'Burn severity (dNBR, USGS)', rdnbrLegend: 'Burn severity (RdNBR, Miller & Thode 2007)',
			rdnbrBar: 'RdNBR (layer under the classes)', references: 'References',
			perimeter: 'Perimeter of the burned area',
			perimeterHelp: 'The polygons of the burned pixels, to download them or to use them as the region of other ' +
				'analyses (e.g. the NDVI of the years after the fire). Burned from: empty, the value of the classes of ' +
				'the index (dNBR 0.1, RdNBR 0.069); the RBR has no classes. Without the patches of less than the ' +
				'smallest area, and with the unburned islands of less than it filled (0: every pixel). Patches: all, ' +
				'only the largest or only the one nearest to a point (the one that contains it): the fire alone in a ' +
				'large region; the classes are still those of the whole region.',
			keep: 'Patches', keep_all: 'all', keep_largest: 'the largest', keep_nearest: 'nearest to (lon, lat)',
			keepPoint: 'The point, lon, lat in degrees with a decimal point, e.g. -3.42, 37.01 (longitude -180 to ' +
				'180, latitude -90 to 90).',
			perimeterKept: 'Kept: %s', keptLargest: 'the largest burned patch',
			keptNearest: 'the burned patch nearest to the point %s, %s (lon, lat)',
			offsetUse: 'Use this region as the offset region', offsetClear: 'Clear',
			offsetNone: 'Offset region: none. An unburned area near the fire, of the same vegetation: choose it ' +
				'as the region and press the button; then choose the region of the fire.',
			offsetIs: 'Offset region: %s. Its median dNBR (the change that is not the fire: phenology, drought, the ' +
				'drying of pastures) is subtracted from the dNBR before the classes, the RBR and the RdNBR (Miller & ' +
				'Thode 2007, Parks et al. 2014).',
			offsetValue: 'dNBR offset (median of the offset region, subtracted): %s',
			offsetApply: 'the app takes the offset region with its button (Burn severity: Use this region as the ' +
				'offset region)',
			paramsNoOffset: 'The offset region (%s) is not written: the app cannot give it as a region of the tools.',
			burnedFrom: 'Burned from', smallest: 'smallest', perimeterButton: 'Compute the perimeter',
			perimeterNumbers: 'Burned from and smallest have to be numbers (smallest, 0 or more).',
			perimeterHa: '%s ha in %s patches', noBurned: 'No burned pixel (%s ≥ %s) in patches of the smallest area.',
			perimeterLayer: 'perimeter', useRegion: 'Use as the region', burnedArea: 'Burned area',
			geojson: 'Download GeoJSON', kml: 'Download KML',
			about: 'About MonitorEO', manual: 'Manual', repository: 'Code', cite: 'How to cite', disclaimer: 'Disclaimer',
			computing: 'Computing…', progress: 'Computing… %s of %s steps', close: 'Close', csv: 'Download CSV',
			query: 'Query pixel', queryOn: 'Query pixel: on (click on the map)',
			queryPoint: 'Pixel at %s, %s', queryNone: 'No layer of a result on the map.',
			queryNoData: 'no data', queryScale: 'Values at the scale of the map view, %s m (as the Inspector of the ' +
				'Code Editor): zoom in for the pixel of the data.',
			queryBusy: 'The pixel before is still being computed: wait to click on another one.',
			querySeries: 'Its time series, the one computed (%s), at this pixel:', querySeriesWait: 'Computing its time ' +
				'series at this pixel…',
			chartHelp: 'The ⤢ button of the chart opens it in another tab, where it can be downloaded as an image.',
			scaleNote: 'Computed on pixels of %s m.', dataSource: 'Data:', manualOf: 'What it is (manual):', date: 'Date', season_: 'Season', to_: ' to ', value: 'Value', reference: 'Reference',
			yearAxis: 'Year', periodMean: 'mean', senLine: 'Sen line', changeLine: 'line of each part of the period', changesAbout: 'changes about',
			senUntil: 'Sen until then', pUntil: 'p until then', senSince: 'Sen since then', pSince: 'p since then', orStep: 'or a step in', part: 'Part of the year', significantShort: 'signif.',
			yes: 'yes', no: 'no', klass: 'Class', hectares: 'ha', dnbr: 'dNBR',
			tooBig: 'The region is too big for this app (%s km²; at most %s km²).',
			largeOnly: 'The region has %s km²: above %s km², this app only computes data of pixels of %s m or more ' +
				'(MODIS, the climate), on pixels of 1 to 10 km.',
			s2TooBig: 'Sentinel-2 is only available for regions up to %s km² (this one has %s): choose Landsat or MODIS.',
			fineTooBig: '%s has pixels of %s m: collections of images with pixels of %s m or less, like Sentinel-2, are ' +
				'only available for regions up to %s km² (this one has %s).',
			tooManyDays: '%s days with images (at most %s): use a shorter period or season.',
			tooManySteps: '%s steps (at most %s): use a longer step or a shorter period.',
			dailyCompare: 'To compare periods or compute trends, the step cannot be daily.',
			fewYears: 'Trends need a period of at least two years.',
			fewWhole: 'The period has fewer than 2 years with all their images (the others have a gap of the collection or are ' +
				'not whole), and a trend needs 2 at least, better 8 or more: choose a longer period, or a season without the gap.',
			badDate: 'Not a valid date: "%s". Use YYYY-MM-DD (and MM-DD for the season).',
			endBeforeStart: 'Period %s / %s: the end is before the start.', error: 'Error: ',
			noData: 'No data in that period.',
			rangeNote: 'Colours with the range of the catalog: Earth Engine could not compute the percentiles of the ' +
				'colour range over the region.',
			rangeNoteData: 'Colours of a fixed range (0 to 1; −0.1 to 0.1 for a difference): Earth Engine could not ' +
				'compute the percentiles of the colour range over the region.',
			colourRange: 'Colour range (percentiles)', rangeMin: 'Min', rangeMax: 'Max', rangeOptional: 'optional',
			colourRangeNote: 'Every map (also the comparison, the trend map, the animation and the true colour) ' +
				'stretches its colours between these percentiles of its own values over the region; Min and Max, if ' +
				'given, are its ends. The true colour keeps the percentiles 2 and 98 unless these are changed, and takes ' +
				'no Min and Max; the classes, the burn severity and the tau and p-value of a trend keep their fixed ' +
				'colours.',
			colourRangeSee: 'Colours: the colour range of Map.',
			sameColours: 'Same colours in every frame',
			animFramesEach: '%s frames, each with the colours of its own values (its range in brackets): %s.',
			st_percentiles: 'Colours: p%s–p%s of %s.',
			st_symmetric: 'Colours: symmetric around 0, up to the largest of |p%s| and |p%s| of %s.',
			st_minGiven: 'Colours: minimum given, maximum the p%s of %s.',
			st_maxGiven: 'Colours: maximum given, minimum the p%s of %s.',
			rgbNoEnds: 'the true colour of the app takes no minimum nor maximum (its reflectance): only percentiles',
			st_minGivenSym: 'Colours: minimum given, the other end symmetric around 0, the largest of |p%s| and |p%s| of %s.',
			st_maxGivenSym: 'Colours: maximum given, the other end symmetric around 0, the largest of |p%s| and |p%s| of %s.',
			st_given: 'Colours: range given (Min and Max).',
			st_log: 'Logarithmic scale.',
			st_catalog: 'Colours: range of the catalog (Earth Engine could not compute the percentiles).',
			st_rgbCatalog: 'Colours: reflectance from 0 to 0.3 (Earth Engine could not compute the percentiles).',
			st_fixed: 'Colours: fixed range.',
			st_of_map: 'the map over the region', st_of_difference: 'the difference over the region', st_of_z: 'the z over the region',
			st_of_periods: 'the two periods over the region',
			st_of_frames: 'each frame over the region (each one its own range)',
			st_union: 'Colours: from the lowest of the percentiles %s to the highest of the percentiles %s of the frames over ' +
				'the region (the same colours in every frame).',
			st_unionMinGiven: 'Colours: from the minimum given to the highest of the percentiles %s of the frames over the ' +
				'region (the same colours in every frame).',
			st_unionMaxGiven: 'Colours: from the lowest of the percentiles %s of the frames over the region to the maximum ' +
				'given (the same colours in every frame).',
			st_of_whole: 'the map of the whole period (the same colours in every frame)',
			st_of_totals: 'the median of the frames (the same colours in every frame)',
			st_of_rgb: 'the red, green and blue reflectance over the region',
			assetId: 'Earth Engine ID', assetHint: 'e.g. IDAHO_EPSCOR/TERRACLIMATE', read: 'Read',
			reading: 'Reading the ID in Earth Engine…',
			readFirst: 'Write the ID of an image or a collection of images of Earth Engine and press Read.',
			band: 'Band', useAs: 'Use as', use_collection: 'Images with dates (collection)',
			use_image: 'Fixed image (image)', bandScale: 'Band scale', bandOffset: 'Band offset',
			unit: 'Unit (UDUNITS)', unitHint: 'e.g. mm, degC, kg m-2, 1',
			bandNote: 'Value = stored value × scale + offset, in the unit given. Earth Engine does not give them: read ' +
				'them in the page of the dataset.',
			combine: 'Combine bands', combine_one: 'One band', combine_sum: 'Sum of the bands',
			combine_mean: 'Mean of the bands', bands: 'Bands',
			combineNote: 'Each band × scale + offset; then, on each pixel with data in all of them, their sum or their ' +
				'mean, in the unit of the bands (12 monthly bands in mm sum to mm), on the pixels of the first.',
			combineTwo: 'Check two or more bands to combine them (or choose One band).',
			combineScales: 'The bands checked have pixels of different sizes: they are combined on those of the first ' +
				'(%s m).',
			customFilters: 'These data keep their own mask: the pixel filters of MonitorEO are for the variables of its ' +
				'catalog.',
			datasetPage: 'Page of the dataset', src_data: 'Earth Engine data catalog',
			src_community: 'GEE Community Catalog', src_asset: 'Earth Engine asset', licence: 'Licence',
			licenceInPage: 'licence in its page', type_image: 'image', type_image_collection: 'collection',
			communityTheme: 'Theme of the catalog', dataset: 'Dataset', chooseDataset: 'Choose the dataset',
			communityNote: 'Copy of the index of the GEE Community Catalog (gee-community-catalog.org, CC BY 4.0) of %s.',
			badNumber: '%s: "%s" is not a number.',
			params: 'Parameters of the analysis (JSON)', paramsAnalysis: 'Analysis', paramsShow: 'Show the parameters',
			paramsApply: 'Apply parameters', paramsHint: 'Paste here the parameters of an analysis (JSON)',
			paramsHelp: 'The parameters of an analysis as JSON, the same in every tool of MonitorEO (Python and R ' +
				'packages, command line, QGIS, assistant), to repeat it or take it to another one: Show writes in the box ' +
				'those of the analysis chosen (the last one computed), to copy them (Ctrl+A, Ctrl+C); Apply sets the panel ' +
				'from those pasted in it, without computing, and says which ones are not applied and why. Manual: Earth ' +
				'Engine app.',
			paramsShown: 'Parameters of %s: select the text of the box and copy it.',
			paramsClear: 'Empty the box', paramsReadable: 'The same, to read them:',
			paramsUpdated: 'Parameters of %s, the last one computed: select the text of the box and copy it.',
			paramsSet: '%s (%s): press «%s» to compute it.', paramsAlias: '%s is computed in the app as %s.',
			paramsNotApplied: 'Not applied:',
			paramsVersion: 'Saved with MonitorEO %s, applied in the app of %s: the parameters that changed between them ' +
				'are in Not applied.',
			paramsNoRegion: 'Without region: choose one.', paramsNoLine: 'Without line: draw it (Gradients).',
			paramsOtherSame: 'Right axis: %s; the other tools take the first entry of the collection %s, %s.',
			paramsOtherFilter: 'Right axis: the app computes %s without the %s filter; the other tools, with the same pixel ' +
				'filters on both axes, with it.',
			notParameter: 'not a parameter of %s in the Earth Engine app',
			anOutput: 'an output: each tool writes its own files',
			noAnalysis: 'the Earth Engine app does not have %s: compute it with monitoreo run (the command line), the Python or R package or the MCP server',
			notOption: 'not an option of the app: %s', noWidget: 'the app has no option for it',
			regionFile: 'a file of the computer: the app reads no files; draw the polygon, or give its GeoJSON (geojson)',
			regionKind: 'a region the app cannot use: it takes wdpa_id, admin1, admin2, admin3, sea, sea_at, ecoregion_at, ' +
				'island_at, bbox, boxes, geojson and biome_at within a bbox (within)',
			regionOne: 'the app takes one administrative unit',
			regionPerimeter: 'an official perimeter (%s: EFFIS, Copernicus EMS, a WFS or a file of the web): the app does not download perimeters. Compute it in QGIS (Region: Burnt area (EFFIS) or Copernicus EMS activation), in Python or R or with monitoreo run, or paste its GeoJSON here (geojson)',
			lineDrawn: 'the app takes the line drawn on the map (Gradients: Draw a line and its profile)',
			whereOne: 'the app takes one condition on a variable and one of land cover',
			whereOwn: 'the app computes the condition with its mean over the period of the analysis',
			onlyAlpha: 'the app takes as significant the trends with p < 0.05',
			regionStats: 'Statistics of the region', regionStatsTitle: '%s over the region',
			regionStatsNote: 'With the options of Map; pixels of %s m. cv: coefficient of variation (%%), 100 × ' +
				'standard deviation / mean.',
			zoneOrRegion: 'Statistics of the region or of each band',
			zonesFixed: 'the zones of the app are a fixed layer cut at some values (ELEVATION, SLOPE, TWI...) or the ' +
				'classes of a categorical layer or of a land cover map',
			inResults: 'given in the results of the severity (Perimeter of the burned area)',
			twoPeriods: '%s compares two periods: burn_severity (Burn severity of a fire)',
			withDates: 'the right axis is a variable of the catalog with dates',
			noDaysOfYear: '%s has one image per year: it has no values by day of the year for the right axis',
			noSource: 'without a variable or the ID of the data'
		}
	};

	var METRICS = ['mean', 'median', 'min', 'max', 'p5', 'p10', 'p25', 'p75', 'p90', 'p95', 'std', 'cv', 'count'];
	// the metrics of the images of each period of a fire (those of the QGIS plugin, FIRE_METRICS): the median first
	var FIRE_METRICS = ['median', 'mean', 'min', 'max', 'p5', 'p10', 'p25', 'p75', 'p90', 'p95'];
	var STATS = ['mean', 'median', 'min', 'max', 'std', 'cv', 'p5', 'p10', 'p25', 'p75', 'p90', 'p95'];
	var METRIC_NAMES = {
		es: {mean: 'Media', median: 'Mediana', min: 'Mínimo', max: 'Máximo', std: 'Desviación típica',
			cv: 'Coeficiente de variación (%)', count: 'Número', sum: 'Suma', days: 'Días (de nieve)',
			melt: 'Día de deshielo'},
		en: {mean: 'Mean', median: 'Median', min: 'Minimum', max: 'Maximum', std: 'Standard deviation',
			cv: 'Coefficient of variation (%)', count: 'Count', sum: 'Sum', days: 'Days (snow cover)',
			melt: 'Melt-out day (snow)'}
	};

	var state = {
		lang: 'en', mode: 'wdpa', wdpaText: 'Sierra Nevada', wdpaItems: null, wdpaNames: {}, wdpaId: null, ramsar: false,
		adminText: '', adminLevel: 1, adminCountry: '', adminItems: null, adminNames: {}, adminCode: null,
		seaText: '', seaItems: null, seaNames: {}, seaId: null,  // the oceans and seas (mode sea)
		region: null, regionName: null, info: null,
		regionNotice: null,  // what the search or loading of a region is doing ({text, error}, see regionNotice)
		regionAdmin: null,  // the level of the administrative unit that is the region, or 'sea' (its credits), or null
		// the groups of the panel unfolded (section): the region and the variable at first, the others folded
		open: {region: true, variable: true},
		feedbackOpen: false, help: {}, theme: 'vegetation', ref: 27, period: ['2025-01-01', '2025-12-31'], seasonOn: false, season: ['06-01', '08-31'],
		compareOn: false, other: ['2020-01-01', '2020-12-31'], zOn: false, zFdr: null, zFdrQ: '0.1', zDetrend: false,
		// harmonize: Landsat 5 and 7 as Landsat 8 and 9, on by default where it applies (sensors.OPTIONS)
		quality: {clouds: true, water: true, snow: true, aerosols: true, cloud_score: 0.6, harmonize: true},
		// the filters chosen by the user while a variable with fixed filters (SCF, CF, data by ID) is selected: those of
		// the variable of the right axis of a profile (otherQuality), as chosen_filters of the QGIS plugin
		chosenQuality: null,
		whereOn: false, whereRef: null, whereMin: '1500', whereMax: '',  // where: one condition (default: ELEVATION)
		// on a categorical layer (ECOREGION, BIOME): its classes to keep ('classes') or to leave out ('exclude'), by
		// their codes, and the text of the search of a class by its name
		whereKeep: 'classes', whereCodes: '', whereFind: '',
		// the land cover mask, a condition of where: its map, year (null: the default of the map) and what to do with the land covers
		landcoverOn: false, landcoverMap: 'WorldCover', landcoverYear: null, landcoverUse: 'exclude',
		// the land covers checked to leave out and those to stay with: broad ones (keys) and classes of the map (codes)
		landcoverChosen: {exclude: ['water', 'built'], classes: []},
		landcoverEach: true,  // the classes of the map under each broad land cover
		mapMetric: 'median', temporal: 'period', interannual: 'mean', mapLayer: 'index',  // index, rgb or both
		step: 'monthly', stepMetric: 'mean', stat: 'mean',
		// the steps whose valid pixels are less than this fraction of those of the region have no value (min_coverage; null: by
		// default, those under 0.8 of what the best step sees in the analyses that compare steps, and a warning in the
		// series; 0: all of them kept). commonPixels: each pixel against its own mean of the reference (common_pixels)
		minCoverage: null, commonPixels: false, tide: false,
		trendStep: 'monthly', trendMetric: 'mean', trendTest: 'mk', deseasonalize: false, trendMinYears: '', trendPart: 7, output: 'slope', significant: false,
		fdr: null, fdrQ: '0.1',
		animStep: 'annual', animMetric: 'median', doy: false,
		// the colour range of every map (Colour range, with the options of Map): its percentiles (maps.STRETCH by
		// default) and the minimum and maximum given ('': from its percentile); the animation, one range for every frame
		// (that of the map of the period) unless sameColours is false: each frame its own range
		pctLo: String(mo.STRETCH[0]), pctHi: String(mo.STRETCH[1]), rangeMin: '', rangeMax: '', sameColours: true,
		pctSet: false,  // whether the user changed the percentiles (else the true colour takes its own, 2 and 98)  // doy: the series with a line per year
		// or, by day of the year, its seasonal profile: the metric between the years ('years': a line per year) and the
		// variable of the right axis ('none', or its ref)
		doyBetween: 'years', doyOther: 'none',
		areaKind: 'landcover', areaMap: 'WorldCover', areaYear: null, areaBreaks: '', areaStep: 'none',  // area by class
		areaChangeOn: false, areaOther: null,  // the changes of the land cover map to another year
		zoneRef: null, zoneCover: null, zoneYear: null, zoneBreaks: '1500, 2000, 2500, 3000', statsWhole: false, drawingLine: false,  // gradients: the bands and the line
		trendZones: false,  // the trend table by the bands of Gradients (zones)
		fireSensor: 'Sentinel-2', fireBefore: ['2025-06-01', '2025-07-31'], fireAfter: ['2025-09-01', '2025-10-31'],
		fireIndex: 'dNBR',
		// the metric of the images of each period of a fire and the season of each year of both (services.burn_severity)
		fireMetric: 'median', fireSeasonOn: false, fireSeason: ['06-01', '09-30'],
		// the offset region of the burn severity (services.burn_severity offset_region): its features, name and region as
		// areas.region takes it (null: the app cannot write it)
		offsetRegion: null, offsetName: null, offsetSpec: null,
		// the recovery after a disturbance (services.recovery_metrics): the event, step, reference years and equilibrium as
		// written, and the control area (its features and name), chosen as the offset region
		recoveryEvent: '', recoveryStep: 'monthly', recoveryRef: '3', recoveryEq: '0.05', recoveryControl: null,
		recoveryName: null,
		// the direction of the change (services.recovery_metrics direction): auto, that of the first year after the event
		recoveryDirection: 'auto',
		// the change map (services.breaks_map): its options as written (mo.checkChanges)
		changeMetric: 'median', changeDirection: 'decrease', changeSort: 'greatest', changeMin: '', changeDuration: '',
		changeFirst: '', changeLast: '', changeSegments: '6', changeRecovery: '0.25', changePval: '0.05',
		// the control ring (services.time_series and recovery_metrics with ring) of the series and of the recovery, and
		// its gap and width as written (both sections)
		anomalyStart: '', anomalyEnd: '', anomalyThreshold: '1.5',  // services.anomalies: reference, threshold
		ringOn: false, recoveryRing: false, ringGap: '150', ringWidth: '1500',
		// the data of Earth Engine of the themes of catalog.OTHER_THEMES: the ID written and the one read (mo.assetInfo),
		// its band, or how several are combined (combine: 'one', 'sum' or 'mean', the band_reducer of the package) and
		// those checked (chosen), use (collection or image), scale, offset and unit as written, why the last ID could
		// not be read (error), and the theme and dataset of the GEE Community Catalog chosen
		catalogText: '', catalogFound: null,  // the search of the Earth Engine data catalog (theme earth_engine)
		data: {text: '', reading: null, asset: null, type: null, dated: false, use: 'collection', bands: [], scales: {},
			band: null, combine: 'one', chosen: [], scale: '', offset: '', unit: '', title: null, source: null,
			page: null, licence: null, error: null, communityTheme: null, communityId: null},
		// the parameters of the analysis as JSON (monitoreo.parameters): the analysis (the function of monitoreo.services
		// of the last one computed, or the one chosen), the region as areas.region takes it (regionSpec) and the line of the
		// last profile (a GeoJSON LineString), the text of the box and what Show or Apply said (paramsReport)
		analysis: 'map_layer', regionSpec: null, line: null, paramsText: '', paramsReport: null
	};
	var run = 0;  // number of the last computation: the answers of older ones are left out

	function t(key) {
		return T[state.lang][key];
	}

	function fmt(text) {
		var args = Array.prototype.slice.call(arguments, 1);
		return text.replace(/%s/g, function () { return String(args.shift()); });
	}

	function num(x, digits) {
		if (x === null || x === undefined) return '';
		var s = Math.abs(x) >= 1000 || x === Math.round(x) ? String(Math.round(x * 100) / 100) :
			Number(x).toPrecision(digits || 4);
		return state.lang === 'es' ? s.replace('.', ',') : s;
	}

	// X with 4 significant digits and no zeros at the end, or rounded to DECIMALS (a coordinate)
	function shortNum(x, decimals) {  // a coordinate (DECIMALS) keeps its dot: «-3.5, 37.1» in both languages
		if (decimals) return String(Number(Number(x).toFixed(decimals)));
		var s = String(Number(Number(x).toPrecision(4)));
		return state.lang === 'es' ? s.replace('.', ',') : s;
	}

	function bigNum(x) {
		var s = String(Math.round(x)).replace(/\B(?=(\d{3})+(?!\d))/g, state.lang === 'es' ? '.' : ',');
		return s;
	}

	// The metrics of the images in the lists of the entry E: also the sum if it is a total (the ET, the precipitation and
	// the water balance: mo.isSummed)
	function metricsOf(e) {
		return mo.isSummed(e) ? METRICS.concat('sum') : METRICS.concat();
	}

	function metricName(m) {
		return METRIC_NAMES[state.lang][m] || (m.charAt(0) === 'p' ? (state.lang === 'es' ? 'Percentil ' : 'Percentile ') +
			m.slice(1) : m);
	}

	// Map, panels and legend --------------------------------------------------------------------------------------

	var map = ui.Map();
	map.setOptions('HYBRID');
	map.setCenter(-3.3, 37.05, 9);
	map.style().set('cursor', 'crosshair');
	var drawing = map.drawingTools();
	drawing.setShown(false);
	drawing.setLinked(false);
	drawing.setDrawModes(['polygon']);
	var controls = ui.Panel({style: {width: '380px', padding: '4px 10px'}});
	var results = ui.Panel({style: {width: '460px', padding: '4px 10px', shown: false}});
	var legend = ui.Panel({style: {position: 'bottom-left', padding: '6px 8px', shown: false}});
	// in a narrow window, the buttons on the map to go back to the panel or to the results (see layout)
	function navPanel() {
		return ui.Panel([], ui.Panel.Layout.flow('horizontal'), {position: 'top-center', padding: '0', shown: false});
	}
	var mapNav = navPanel();
	var mapNavs = [mapNav];  // those of the maps shown: the map of the app, or the left map of a swipe
	var resultsNav = ui.Panel([], ui.Panel.Layout.flow('horizontal'));  // on top of the results
	map.add(legend);
	map.add(mapNav);
	// Query pixel: on, a click on the map gives the values of the layers of the results there (not a region), and the
	// time series of that pixel if one was computed (lastSeries); off, the click chooses regions again
	// queryPending: the requests of the last query not yet answered (its values, its series): the clicks meanwhile are
	// left out, so that a series of a pixel is not computed again and again
	var querying = false, lastSeries = null, queryRun = 0, queryPending = 0, queryBusyNote = null;
	var queryOut = ui.Panel([], ui.Panel.Layout.flow('vertical'), {shown: false, maxWidth: '360px', maxHeight: '420px'});
	var queryButton = ui.Button({label: t('query'), onClick: function () {
		querying = !querying;
		queryButton.setLabel(t(querying ? 'queryOn' : 'query'));
		if (!querying) {
			queryRun += 1;  // the answers on the way are left out
			queryPending = 0;
			queryBusyNote = null;
			queryOut.clear();
			queryOut.style().set('shown', false);
		}
	}});
	map.add(ui.Panel([queryButton, queryOut], ui.Panel.Layout.flow('vertical'), {position: 'bottom-right',
		padding: '4px'}));
	ui.root.clear();
	ui.root.setLayout(ui.Panel.Layout.flow('horizontal'));
	ui.root.add(controls);
	ui.root.add(map);
	ui.root.add(results);
	var regionLayer = null;
	var regionLoad = null, infoOf = null;  // the region chosen that is loading, and that whose area is asked (regionWaits)
	var waitSaid = false;  // whether the results say that the region is loading
	var busy = false;  // whether the results wait for a computation (Computing..., its progress)

	// The layout of the window. Wide, the panel of controls (380 px), the map and, once there is an answer, the results
	// (460 px) side by side. NARROW (a phone: a window under NARROW_WIDTH px, as ui.root.onResize says), one of them
	// at a time over the whole width (VIEW: 'controls', 'map' or 'results'), with buttons to go from one to another: on
	// the map (mapNav), on top of the panel (render) and of the results (show). resultsOpen: whether the results are
	// open (not closed), whether or not a narrow window shows them now; mainMap: the widget between the panels, the map
	// of the app or the swipe of two periods (swipePeriods)
	var NARROW_WIDTH = 800;
	var narrow = false, view = 'controls', resultsOpen = false, mainMap = map;
	var NAV = {margin: '4px 4px 0 0', fontWeight: 'bold'};

	function layout() {
		controls.style().set('width', narrow ? '100%' : '380px');
		results.style().set('width', narrow ? '100%' : '460px');
		controls.style().set('shown', !narrow || view === 'controls');
		mainMap.style().set('shown', !narrow || view === 'map');
		results.style().set('shown', resultsOpen && (!narrow || view === 'results'));
		mapNavs.forEach(function (nav) {
			nav.clear();
			if (narrow) {
				nav.add(ui.Button({label: t('navControls'), style: NAV, onClick: function () { setView('controls'); }}));
				if (resultsOpen) {
					nav.add(ui.Button({label: t('navResults'), style: NAV, onClick: function () { setView('results'); }}));
				}
			}
			nav.style().set('shown', narrow);
		});
		resultsNav.clear();
		if (narrow) navRow('results').forEach(function (w) { resultsNav.add(w); });
	}

	function setView(v) {
		view = v === 'results' && !resultsOpen ? 'controls' : v;
		layout();
		if (view === 'map') reframe();
	}

	// The buttons of a narrow window on top of the panel (HERE: 'controls') or of the results: to the map, and to the
	// other one
	function navRow(here) {
		var w = [ui.Button({label: t('navMap'), style: NAV, onClick: function () { setView('map'); }})];
		if (here === 'results') {
			w.push(ui.Button({label: t('navControls'), style: NAV, onClick: function () { setView('controls'); }}));
		} else if (resultsOpen) {
			w.push(ui.Button({label: t('navResults'), style: NAV, onClick: function () { setView('results'); }}));
		}
		return w;
	}

	// The results opened (an answer, or a message) or closed: a narrow window shows them when they open, and the panel
	// when they close; the map, narrower or wider, frames the region again (reframe)
	function openResults(open) {
		open = Boolean(open);
		var changed = open !== resultsOpen;
		resultsOpen = open;
		if (narrow && open && view === 'controls') view = 'results';
		if (narrow && !open && view === 'results') view = 'controls';
		layout();
		if (changed && !narrow) reframe();
	}

	// The region framed on the map: its bounds (setRegion), whether the map still shows it as the app framed it (kept:
	// not if the user moved or zoomed the map since then) and until when a move of the map is the app's own (until, in
	// ms: centerObject, or the map resized by the results opening, moves it too). When the map changes size (the
	// results open or close, a narrow window shows it) the region is framed again, once the new layout is drawn
	var frame = {bounds: null, kept: false, until: 0};
	var afterLayout = ui.util && ui.util.setTimeout ? function (f) { ui.util.setTimeout(f, 300); } : function (f) { f(); };

	function frameRegion() {
		if (!frame.bounds || !frame.kept || swiped || (narrow && view !== 'map')) return;
		frame.until = Date.now() + 3000;
		map.centerObject(ee.Geometry(frame.bounds));
	}

	function reframe() {
		if (!frame.kept) return;
		frame.until = Date.now() + 3000;
		afterLayout(frameRegion);
	}

	function userMoved() {
		if (Date.now() > frame.until) frame.kept = false;
	}
	if (map.onChangeCenter) map.onChangeCenter(userMoved);
	if (map.onChangeZoom) map.onChangeZoom(userMoved);

	var H = {fontWeight: 'bold', fontSize: '13px', margin: '10px 0 4px 8px'};  // a header inside a section
	var SMALL = {fontSize: '12px', color: '#555'};
	// the warnings of the period of a result (days without images of its data, Landsat not harmonized: mo.checkPeriod),
	// over it
	var WARNING = {fontSize: '12px', color: '#b35900', whiteSpace: 'pre-wrap'};

	function header(text) {
		return ui.Label(text, H);
	}

	// A group of the panel folded under its title, so that only the groups the user opens show their options: a button
	// ▸ TITLE (with SUMMARY, what is chosen in it, while it is folded) that unfolds it (▾ TITLE) or folds it again, and
	// the panel of its WIDGETS, built even when folded (only hidden: the parameters applied and the tests find them).
	// Whether it is open (state.open[KEY]) is kept when the panel is drawn again
	var SECTION = {fontWeight: 'bold', fontSize: '14px', margin: '10px 0 2px 0', padding: '0', color: '#1a1a1a'};
	// The sections of the panel, made once (sectionOf) and filled again at each render (fillSection), so that the
	// panel is not cleared and the page keeps its scroll: {key: {head, content, title, summary}}
	var sections = {};
	function sectionLabel(key) {
		var s = sections[key];
		return (state.open[key] ? '▾ ' : '▸ ') + s.title + (!state.open[key] && s.summary ? ' · ' + s.summary : '');
	}

	// The title button and the panel of the section KEY, made once: [head, content]
	function sectionOf(key) {
		if (sections[key]) return sections[key];
		var s = sections[key] = {title: '', summary: ''};
		s.content = ui.Panel([], ui.Panel.Layout.flow('vertical'), {shown: Boolean(state.open[key]),
			margin: '0 0 6px 6px'});
		s.head = ui.Button({label: '', style: SECTION, onClick: function () {
			state.open[key] = !state.open[key];
			s.content.style().set('shown', state.open[key]);
			s.head.setLabel(sectionLabel(key));
		}});
		return s;
	}

	// The section KEY with its TITLE, WIDGETS and SUMMARY (on its title while it is folded), in place
	function fillSection(key, title, widgets, summary) {
		var s = sectionOf(key);
		s.title = title;
		s.summary = summary;
		s.head.setLabel(sectionLabel(key));
		s.content.style().set('shown', Boolean(state.open[key]));
		s.content.clear();
		widgets.forEach(function (w) { s.content.add(w); });
		return s;
	}

	// The title of a group of the panel with a button ? beside it that shows or hides, under it, its help (the text
	// KEY + 'Help') and a link to its section of the manual (the text KEY + 'Manual'; PAGES: the page#section in
	// Spanish and in English), as the ⓘ of the QGIS plugin
	var HELP_BUTTON = {padding: '0', margin: '10px 0 0 2px', fontWeight: 'bold', color: '#1a73e8'};
	var HELP_TEXT = {fontSize: '12px', color: '#333', backgroundColor: '#eef3fb', padding: '6px 8px',
		margin: '0 8px 4px 8px', whiteSpace: 'pre-wrap'};
	function helpHeader(text, key, pages) {
		var w = [row(header(text), ui.Button({label: '?', style: HELP_BUTTON, onClick: function () {
			state.help[key] = !state.help[key];
			render();
		}}))];
		if (state.help[key]) {
			w.push(ui.Label(t(key + 'Help'), HELP_TEXT));
			w.push(ui.Label('→ ' + t(key + 'Manual'), {fontSize: '12px', margin: '0 8px 4px 8px'},
				mo.CATALOG.about.manual + '/' + pages[state.lang === 'en' ? 1 : 0]));
		}
		return w;
	}

	function row() {
		return ui.Panel(Array.prototype.slice.call(arguments), ui.Panel.Layout.flow('horizontal'));
	}

	function box(value, onChange, width) {
		return ui.Textbox({value: value, onChange: onChange, style: {width: width || '100px'}});
	}

	function select(items, value, onChange, width) {
		return ui.Select({items: items, value: value, onChange: onChange, style: {width: width || '160px'}});
	}

	function check(label, value, onChange) {
		return ui.Checkbox({label: label, value: value, onChange: onChange});
	}

	function button(label, onClick) {
		return ui.Button({label: label, onClick: onClick});
	}

	// The map of the app again in place of the two maps of a swipe (swipePeriods), so that nothing is drawn on a map
	// that is not shown
	var swiped = false;
	function oneMap() {
		if (!swiped) return;
		ui.root.widgets().set(1, map);
		swiped = false;
		mainMap = map;
		mapNavs = [mapNav];
		layout();
	}

	// Results: a panel to the right of the map, with the answer of the last computation (and the map of the app, if a
	// swipe was shown): unless BARE (a message: computing, an error...), over it the warnings of its period (the days
	// without images of its data, Landsat not harmonized, see mo.checkPeriod) and under it the data its values come from («Data: ...», as the
	// charts of the package), those of the computation that is running (runNotes: a click that fails before it
	// starts, or a newer one, does not change them), and the disclaimer
	var runNotes = mo.notes(), shownNotes = null;
	// The warnings of the computation in the panel of its result, if it is shown, in order of importance
	function showNotes() {
		if (!shownNotes) return;
		shownNotes.clear();
		if (runNotes.warnings.length) shownNotes.add(ui.Label('⚠ ' + mo.inOrder(runNotes.warnings).join('\n⚠ '), WARNING));
	}
	// The warning TEXT of the KIND (mo.inOrder) that comes beside the computation, before its result or after it: in its place among them
	function noteLate(text, kind) {
		mo.withNotes(runNotes, function () { mo.noteWarning(text, kind); });
		showNotes();
	}
	function show(widgets, bare) {
		busy = false;
		oneMap();
		results.clear();
		results.add(row(ui.Label('MonitorEO', {fontWeight: 'bold', fontSize: '16px', stretch: 'horizontal'}),
			button(t('close'), function () {
				oneMap();
				openResults(false);
			})));
		results.add(resultsNav);  // the buttons of a narrow window (layout), empty in a wide one
		var notes = runNotes;
		shownNotes = bare ? null : ui.Panel();
		if (shownNotes) results.add(shownNotes);
		showNotes();
		widgets.forEach(function (w) { results.add(w); });
		if (!bare) manualLinks().forEach(function (w) { results.add(w); });  // what each variable is, in the wiki
		var source = bare ? null : mo.sourceText(notes);
		if (source) results.add(ui.Label(t('dataSource') + ' ' + source, SMALL));
		if (!bare) results.add(disclaimer());
		openResults(true);
	}

	// The sections of the manual (the wiki) that explain the variables of the analysis computed (services: the
	// manual of each result, wiki.variable_links): that of the burn index, none for a land cover map, else that of the
	// variable (the data of Earth Engine by their ID: theirs), of the right axis of a profile and of the zones
	function manualLinks() {
		var names = [];
		if (state.analysis === 'burn_severity') {
			names.push(state.fireIndex || 'dNBR');
		} else if (!(state.analysis === 'area_by_class' && state.areaKind === 'landcover')) {
			var e = entry();
			names.push(e.custom ? null : e.index);
			if (state.analysis === 'time_series' && state.doyOther && state.doyOther !== 'none' && isProfile()) {
				names.push(mo.byRef(state.doyOther).index);
			}
			if ((state.analysis === 'region_stats' ? !state.statsWhole : state.analysis === 'trend_table' && state.trendZones) &&
				!state.zoneCover) {
				names.push(zoneEntry().index);
			}
		}
		var seen = {}, links = [];
		names.forEach(function (n) {
			var s = mo.wikiSection(n, state.lang);
			if (s && !seen[s.url]) {
				seen[s.url] = true;
				links.push(ui.Label(t('manualOf') + ' ' + s.title, SMALL, s.url));
			}
		});
		return links;
	}

	function message(text, error) {
		if (error && narrow) view = 'results';  // an error (of a click on the map too) is seen at once
		show([ui.Label(text, {color: error ? '#b00020' : '#333', whiteSpace: 'pre-wrap'})], true);
		busy = !error && !state.drawingLine;
	}

	function fail(error) {
		message(t('error') + error, true);
	}

	// No data in that period: an answer, with the warnings of its period that explain it (e.g. it begins after the last
	// image of data that ended) and its data, not a bare message
	function noData() {
		show([ui.Label(t('noData'), {color: '#b00020', whiteSpace: 'pre-wrap'})]);
	}

	function start() {
		run += 1;
		runNotes = mo.notes();  // those of the specs of this computation (guarded made them new): shown with its answer
		message(t('computing'));
		return run;
	}

	function colourBar(vis, title, note, log, low) {
		legend.clear();
		addColourBar(vis, title, null, null, note, log, low);
	}

	// The colour bar of VIS with its TITLE at the end of the legend, or of PANEL (MARGIN: that of the title; below the
	// classes of the RdNBR, that of its continuous layer), and under it NOTE (how its range was computed: stretchText);
	// with LOG (mo.isLog), on a logarithmic axis, with the value in its middle; LOW: the text of its lowest value, if another
	function addColourBar(vis, title, margin, panel, note, log, low) {
		panel = panel || legend;
		panel.add(ui.Label(title, {fontWeight: 'bold', fontSize: '12px', margin: margin || '0 0 4px 0'}));
		panel.add(ui.Thumbnail({image: ee.Image.pixelLonLat().select(0), params: {bbox: [0, 0, 1, 0.1],
			dimensions: '200x12', format: 'png', min: 0, max: 1, palette: log ? mo.legendColours(vis.palette, vis.min, vis.max) :
				vis.palette}, style: {margin: '0'}}));
		if (log) {
			panel.add(row(ui.Label(num(vis.min), {fontSize: '11px', margin: '0', width: '75px'}),
				ui.Label(num(Math.sqrt(vis.min * vis.max)), {fontSize: '11px', margin: '0', width: '50px', textAlign: 'center'}),
				ui.Label(num(vis.max), {fontSize: '11px', margin: '0', width: '75px', textAlign: 'right'})));
		} else panel.add(row(ui.Label(low || num(vis.min), {fontSize: '11px', margin: '0'}),
			ui.Label(num(vis.max), {fontSize: '11px', margin: '0 0 0 150px'})));
		if (note) panel.add(ui.Label(note, {fontSize: '11px', color: '#555', margin: '2px 0 0 0', maxWidth: '220px'}));
		panel.style().set('shown', true);
	}

	// The legend of a map with only its significant pixels, TITLE, that has none: no colours (services._no_colours)
	function emptyLegend(title) {
		legend.clear();
		legend.add(ui.Label(title, {fontWeight: 'bold', fontSize: '12px', margin: '0 0 4px 0'}));
		legend.add(ui.Label(t('noneSignificant'), {fontSize: '11px', margin: '0'}));
		legend.style().set('shown', true);
	}

	// The range of the true colour VIS ({bands, min, max}) in words, its reflectance with 3 decimals: it has no colour
	// bar
	function rgbCaption(vis) {
		function reflectance(x) {
			var s = String(Math.round(x * 1000) / 1000);
			return state.lang === 'es' ? s.replace('.', ',') : s;
		}
		return fmt(t('rgbLegend'), reflectance(vis.min), reflectance(vis.max));
	}

	// The legend of the true colour VIS: TITLE and its range, or only its range below the colour bar of the index of
	// the same map (BELOW: the layer Both)
	function rgbLegend(vis, title, below, note) {
		if (!below) {
			legend.clear();
			legend.add(ui.Label(title, {fontWeight: 'bold', fontSize: '12px', margin: '0 0 4px 0'}));
		}
		legend.add(ui.Label(rgbCaption(vis), {fontSize: '11px', margin: below ? '4px 0 0 0' : '0'}));
		if (note) legend.add(ui.Label(note, {fontSize: '11px', color: '#555', margin: '2px 0 0 0', maxWidth: '220px'}));
		legend.style().set('shown', true);
	}

	function classLegend(title, names, colours) {
		legend.clear();
		legend.add(ui.Label(title, {fontWeight: 'bold', fontSize: '12px', margin: '0 0 4px 0'}));
		names.forEach(function (name, i) {
			legend.add(row(ui.Label('', {backgroundColor: '#' + colours[i], padding: '7px', margin: '2px 6px 2px 0'}),
				ui.Label(name, {fontSize: '11px', margin: '2px 0'})));
		});
		legend.style().set('shown', true);
	}

	// Region --------------------------------------------------------------------------------------------------------

	// The region FC, named NAME (null: by the names of its features, then with SUFFIX), which is SPEC as areas.region
	// takes it (the region of the parameters of the analysis: {wdpa_id: id}, {bbox: [w, s, e, n]}...); ADMIN: the level of
	// the administrative unit it is (1 and 2: FAO GAUL 2025; 3: the municipalities of Spain of the IGN), whose credits
	// are shown with it
	function setRegion(fc, name, spec, suffix, admin) {
		regionLoad = null;  // the region being loaded is this one, or is left behind by it
		oneMap();  // its layer on the map shown
		var named = name !== null && name !== undefined;
		state.region = fc;
		state.regionName = named ? name : t('loadingRegion');
		state.regionSpec = spec || null;
		state.regionAdmin = admin || null;
		state.regionNotice = null;
		state.info = null;
		infoOf = fc;
		shownAgain();
		waitSaid = false;
		if (busy) {  // its answers would mix this region with the one it was started on
			run += 1;
			message(t('regionChanged'), true);
		}
		lastSeries = null;  // that of the region before
		frame.bounds = null;
		if (regionLayer) map.layers().remove(regionLayer);
		regionLayer = outline(map.addLayer(ee.FeatureCollection(fc).style({color: 'ffff00', fillColor: '00000000',
			width: 2}), {}, named ? name : ''));
		var ask = {info: mo.regionInfo(fc), n: fc.size()};
		if (!named) ask.names = fc.aggregate_array('name');
		ee.Dictionary(ask).evaluate(function (d, error) {
			if (state.region !== fc) return;
			infoOf = null;
			if (error) {
				shownAgain();
				return fail(error);
			}
			state.info = d.info;
			state.info.n = d.n;
			state.info.crs = mo.regionCrs(d.info);  // areas.auto_crs: the UTM zone of the centre, or EPSG:6933 (its WKT) if wide
			if (!named) {
				state.regionName = (d.names || []).join(', ') + (suffix || '');
				if (regionLayer && regionLayer.setName) regionLayer.setName(state.regionName);
			}
			shownAgain();
			render();
		});
		// apart from the others: if it fails (a region with a very complex outline), only its warning is given
		var valid = {};
		state.validAreas = valid;
		ee.Dictionary(mo.inValidAreas(fc.geometry(100))).evaluate(function (v) {
			for (var ref in v || {}) valid[ref] = v[ref];
		});
		fc.geometry().bounds(1000).evaluate(function (b) {
			if (!b || state.region !== fc) return;
			frame.bounds = b;
			frame.kept = true;
			frameRegion();
		});
		render();
	}

	// A region chosen that Earth Engine has to answer before setRegion (the outline of a protected area, the name of what
	// is at a point): until then the panel still has the region before, and nothing is computed (regionWaits). Returns
	// what its answer gives to regionCame. SPEC: the region, if it is one of a list of the panel (chosenIn)
	function loadRegion(spec) {
		regionLoad = {spec: spec || {}};
		state.regionNotice = null;  // that of a search or of an error before; the panel says that it is loading
		render();
		return regionLoad;
	}

	// The answer of the region LOAD (loadRegion) came: true, and it no longer waits; false if another region was chosen
	// meanwhile, whose answer or outline is the one that counts
	function regionCame(load) {
		if (load !== regionLoad) return false;
		regionLoad = null;
		shownAgain();
		return true;
	}

	// The parameters shown while a region was loading, again now that it came (or failed); not over a JSON pasted in the
	// box meanwhile, as computed()
	function shownAgain() {
		var report = state.paramsReport;
		if (report && report.loading && state.paramsText === report.text) state.paramsReport = parametersReport(report.shown);
	}

	// Nothing of the kind chosen at the point of a click (TEXT): the region does not change; said in the results too if
	// they were telling to wait for it
	function nothingThere(text) {
		var said = waitSaid;
		waitSaid = false;
		regionNotice(text, true);
		if (said) message(text, true);
	}

	// Whether the region chosen is still loading: its outline or name (loadRegion) or its area (setRegion). It says so
	// in the results, instead of computing over the region before
	function regionWaits() {
		if (!regionLoad && !(infoOf && infoOf === state.region)) return false;
		var before = busy;
		message(t('regionWait'), true);
		busy = before;  // a computation started before goes on
		waitSaid = true;
		return true;
	}

	function km2(m2) {
		return m2 / 1e6;
	}

	// What the search or the loading of a region is doing (TEXT: searching, loading the region, nothing found; null:
	// nothing), under the options of the region in the panel: the results, which would open beside the map and narrow
	// it, keep what they show
	function regionNotice(text, error) {
		// a narrow window showing the map (a click on it): the panel is hidden, so an error goes to the results
		if (error && narrow && view === 'map') {
			state.regionNotice = null;
			render();
			return message(text, true);
		}
		state.regionNotice = text ? {text: text, error: Boolean(error)} : null;
		render();
	}

	// An error of a search or of the loading of a region: the notice goes, the error is shown in the results
	function regionFailed(error) {
		state.regionNotice = null;
		render();
		fail(error);
	}

	map.onClick(function (coords) {
		if (querying) return queryPixel(coords);
		if (state.mode === 'sea') {  // the sea at the point: {sea_at: [lon, lat]}
			var sea = mo.seaAt(coords.lon, coords.lat);
			var seaLoad = loadRegion();
			sea.aggregate_array('name').evaluate(function (names, error) {
				if (!regionCame(seaLoad)) return;
				if (error) return regionFailed(error);
				if (!(names && names.length)) return nothingThere(t('noSeaHere'));
				setRegion(sea, names[0], {sea_at: [coords.lon, coords.lat]}, undefined, 'sea');
			});
			return;
		}
		if (state.mode !== 'ecoregion' && state.mode !== 'island' && state.mode !== 'biome') return;
		var biome = state.mode === 'biome', fc, point = [coords.lon, coords.lat], spec = {};
		if (biome) {  // a whole biome spans continents: its part in the map view, the region {biome_at, within: bbox}
			var inside = mo.bboxRegion(map.getBounds()).geometry(mo.WITHIN_MAX_ERROR);
			fc = mo.withinRegion(mo.biomeAt(coords.lon, coords.lat, inside), inside);
			spec = {biome_at: point, within: {bbox: map.getBounds()}};
		} else {
			fc = state.mode === 'island' ? mo.islandAt(coords.lon, coords.lat) : mo.ecoregionAt(coords.lon, coords.lat);
			spec[state.mode === 'island' ? 'island_at' : 'ecoregion_at'] = point;
		}
		var load = loadRegion();
		fc.aggregate_array('name').evaluate(function (names, error) {
			if (!regionCame(load)) return;
			if (error) return regionFailed(error);
			if (!(names && names.length)) return nothingThere(t(biome ? 'noBiome' : 'nothingHere'));
			setRegion(fc, biome ? names[0] + ' · ' + t('mapView') : names[0], spec);
		});
	});

	// LAYER marked as an outline (a region, the ring, the burnt polygons: images of FeatureCollection.style), not a
	// result: Query pixel leaves it out
	function outline(layer) {
		layer.monitoreoOutline = true;
		return layer;
	}

	// The values at the point COORDS of the layers of images on the map (shown), at the scale of the map view, as the
	// Inspector of the Code Editor; then the time series computed last, at that pixel
	function queryPixel(coords) {
		if (queryPending > 0) {  // still computing: the click is left out, and it says so (once)
			if (!queryBusyNote) {
				queryBusyNote = ui.Label(t('queryBusy'), {fontSize: '12px', color: '#b00020'});
				queryOut.add(queryBusyNote);
			}
			return;
		}
		queryBusyNote = null;
		var id = ++queryRun, point = ee.Geometry.Point([coords.lon, coords.lat]);
		var scale = Math.max(1, Math.round(map.getScale()));
		var images = [], names = [];
		var list = map.layers();
		for (var i = 0; i < list.length(); i++) {
			var l = list.get(i), obj = l.getEeObject();
			if (l.getShown() && !l.monitoreoOutline && obj instanceof ee.Image) {
				images.push(obj);
				names.push(l.getName());
			}
		}
		queryOut.clear();
		queryOut.style().set('shown', true);
		queryOut.add(ui.Label(fmt(t('queryPoint'), shortNum(coords.lon, 5), shortNum(coords.lat, 5)), {fontWeight: 'bold'}));
		// the values, then the series: each in its panel, whichever comes first
		var values = ui.Panel([], ui.Panel.Layout.flow('vertical')), series = ui.Panel([], ui.Panel.Layout.flow('vertical'));
		queryOut.add(values);
		queryOut.add(series);
		if (!images.length) {  // no layer of an image: the series, if one was computed
			if (!lastSeries) values.add(ui.Label(t('queryNone'), SMALL));
		} else {
			var wait = ui.Label(t('computing'), SMALL);
			values.add(wait);
			queryPending += 1;
			try {
				ee.List(images.map(function (img) {
					return img.reduceRegion({reducer: ee.Reducer.first(), geometry: point, scale: scale});
				})).evaluate(function (got, error) {
					if (id !== queryRun) return;
					answered();
					values.remove(wait);
					if (error) return values.add(ui.Label(String(error), {fontSize: '12px', color: '#b00020'}));
					got.forEach(function (v, k) {
						var bands = Object.keys(v || {});
						var text = bands.length ? bands.map(function (b) {
							return (bands.length > 1 ? b + ' ' : '') + (v[b] === null ? t('queryNoData') : shortNum(v[b]));
						}).join(' · ') : t('queryNoData');
						values.add(ui.Label(names[k] + ': ' + text, {fontSize: '12px', margin: '2px 8px'}));
					});
					values.add(ui.Label(fmt(t('queryScale'), num(scale)), SMALL));
				});
			} catch (err) {  // an error before Earth Engine: no answer will come
				answered();
				values.clear();
				values.add(ui.Label(String(err.message || err), {fontSize: '12px', color: '#b00020'}));
			}
		}
		if (lastSeries) {
			queryPending += 1;
			try {
				pixelSeries(id, point, coords, series);
			} catch (err) {  // an error before Earth Engine: no answer will come
				answered();
				series.clear();
				series.add(ui.Label(String(err.message || err), {fontSize: '12px', color: '#b00020'}));
			}
		}
	}

	// A request of the last query answered: when none is left, a click queries again (and the note of a click left out
	// goes)
	function answered() {
		queryPending = Math.max(0, queryPending - 1);
		if (!queryPending && queryBusyNote) {
			queryOut.remove(queryBusyNote);
			queryBusyNote = null;
		}
	}

	// The time series computed last (lastSeries: its spec, steps, metric and scale) at the pixel POINT, under the values
	function pixelSeries(id, point, coords, out) {
		var ls = lastSeries, wait = ui.Label(t('querySeriesWait'), SMALL);
		out.add(wait);
		var pixel = ee.FeatureCollection([ee.Feature(point, {name: shortNum(coords.lon, 5) + ', ' + shortNum(coords.lat, 5)})]);
		mo.series(ls.spec, pixel, 1, ls.metric, 'mean', ls.scale, state.info && state.info.crs, ls.steps,
			function (error, rows) {
				if (id !== queryRun) return;
				answered();
				out.remove(wait);
				if (error) return out.add(ui.Label(String(error), {fontSize: '12px', color: '#b00020'}));
				rows = markedRows(ls.spec, rows, ls.steps, ls.left, false);
				out.add(ui.Label(fmt(t('querySeries'), ls.name), SMALL));
				if (!rows.some(function (r) { return r.value !== null; })) return out.add(ui.Label(t('queryNoData'), SMALL));
				out.add(seriesChart(rows, ls.entry, ls.name, ls.metric, 'mean', ls.season, ls.annual));
				hollowNote(rows, mo.isDays(ls.metric)).forEach(function (w) { out.add(w); });
				out.add(ui.Label(fmt(t('scaleNote'), num(ls.scale)), SMALL));
			}, function () {}, null);
	}

	// The GeoJSON of GEOMETRY, drawn on the map (a geometry of the client: no request to Earth Engine), or null
	function geojsonOf(geometry) {
		try {
			return geometry.toGeoJSON();
		} catch (err) {
			return null;
		}
	}

	drawing.onDraw(function (geometry) {
		if (state.drawingLine) {  // the line of a profile (Gradients), not a region
			state.drawingLine = false;
			drawing.setShape(null);
			drawing.setDrawModes(['polygon']);
			drawing.setShown(state.mode === 'draw');
			state.line = geojsonOf(geometry);  // the line of transect in the parameters
			return guarded(function () { profile(geometry); })();
		}
		if (state.mode !== 'draw') return;
		drawing.setShape(null);
		var shape = geojsonOf(geometry);
		setRegion(ee.FeatureCollection([ee.Feature(geometry, {name: t('polygon')})]), t('polygon'),
			shape ? {geojson: {type: 'Feature', geometry: shape, properties: {name: t('polygon')}}} : null);
	});

	function searchWdpa() {
		state.wdpaItems = null;
		regionNotice(t('searching'));
		mo.findProtectedAreas(state.wdpaText, 30, state.ramsar).evaluate(function (fc, error) {
			state.regionNotice = null;
			if (error) return regionFailed(error);
			state.wdpaNames = {};
			state.wdpaItems = fc.features.map(function (f) {
				var p = mo.wdpaRow(f.properties);
				var desig = state.lang === 'en' ? p.DESIG_ENG : p.DESIG;
				state.wdpaNames[p.SITE_ID] = p.NAME + ' · ' + desig;
				return {value: p.SITE_ID, label: [p.NAME, desig, p.ISO3, (p.REP_AREA < 10 ? num(p.REP_AREA, 2) :
					bigNum(p.REP_AREA)) + ' km²'].join(' · ') + ' (WDPA ' + p.SITE_ID + ')'};
			});
			if (!state.wdpaItems.length) return regionNotice(t('none'), true);
			render();
			markOutlines(state.wdpaItems);
		});
	}

	// The mark of the protected areas of the list ITEMS whose outline has very few vertices for its size, when Earth Engine
	// answers and that list is still there; without an answer, the list as it is
	var wdpaSelect = null;  // the list of protected areas on the panel

	function markOutlines(items) {
		mo.wdpaOutlines(items.map(function (i) { return i.value; })).evaluate(function (info, error) {
			if (error || !info || state.wdpaItems !== items) return;
			var coarse = mo.coarseOutlines(info);
			if (!Object.keys(coarse).length) return;
			items = state.wdpaItems = items.map(function (i) {
				return coarse[i.value] ? {value: i.value, label: i.label + ' · ' + fmt(t('coarseOutline'), coarse[i.value])} : i;
			});
			if (wdpaSelect) {  // only its items: drawing the panel again would lose what the user is writing
				var chosen = wdpaSelect.getValue();
				wdpaSelect.items().reset(items);
				if (chosen !== null && chosen !== undefined) wdpaSelect.setValue(chosen, false);
			}
		});
	}

	// The administrative units of the level chosen whose name contains the text: of FAO GAUL 2025 (levels 1 and 2, in
	// the country if given) or, level 3, the municipalities of Spain (by name, whatever the case and accents, or by the
	// code of the INE), listed as 'name (province)' and their code. The answer of a search whose level (or kind of
	// region) was changed meanwhile is left out: its codes are of another level, and chooseAdmin builds the region of
	// the level chosen
	function searchAdmin() {
		state.adminItems = null;
		regionNotice(t('searching'));
		var level = state.adminLevel, municipal = Number(level) === 3;
		var found = municipal ? mo.findMunicipalities(state.adminText, 30) :
			mo.findAdminUnits(state.adminText, level, state.adminCountry || null, 30);
		found.evaluate(function (fc, error) {
			if (state.mode !== 'admin' || Number(state.adminLevel) !== Number(level)) return;
			state.regionNotice = null;
			if (error) return regionFailed(error);
			state.adminNames = {};
			state.adminItems = fc.features.map(function (f) {
				var p = f.properties;
				if (municipal) {
					state.adminNames[p.code] = p.name + ' (' + p.province + ')';
					return {value: p.code, label: state.adminNames[p.code] + ' · INE ' + p.code};
				}
				var code = p['GAUL' + level + '_CODE'];
				state.adminNames[code] = p.DISP_EN;
				return {value: code, label: p.DISP_EN + ' (GAUL ' + code + ')'};
			});
			if (!state.adminItems.length) return municipal ? regionNotice(t('noUnit'), true) : unitAtLevel3(level);
			render();
		});
	}

	// No unit of LEVEL (1 or 2) has the text searched: the notice says if a municipality of Spain has it
	// (municipalities.level_hint), at level 3, unless the country given is another one: those of that very name or, if
	// none, those that contain it (or the one of that code of the INE); and that a whole island is another kind of region,
	// unless it is the very name of a municipality out of the islands (municipalities.ISLAND_PROVINCES), or a code
	function unitAtLevel3(level) {
		var country = String(state.adminCountry || '').trim().toUpperCase(), text = state.adminText;
		if ((country && country !== 'ESP') || /^\s*([0-9]{0,4}|[0-9]{6,})\s*$/.test(text)) return regionNotice(t('noUnit'), true);
		mo.findMunicipalities(text, 4).evaluate(function (fc, error) {
			if (state.mode !== 'admin' || Number(state.adminLevel) !== Number(level) || state.adminText !== text) return;
			state.regionNotice = null;
			var found = error ? [] : fc.features.map(function (f) { return f.properties; });
			var same = found.filter(function (p) { return String(p.order).charAt(0) === '0'; });  // see findMunicipalities
			if (same.length) found = same;
			if (!found.length) return regionNotice(t('noUnit'), true);
			var island = !/^\s*[0-9]+\s*$/.test(text) && (!same.length || same.some(function (p) {
				return ['07', '35', '38'].indexOf(String(p.code).slice(0, 2)) >= 0;
			}));
			regionNotice(fmt(t('unitAtLevel3'), found.slice(0, 3).map(function (p) {
				return p.name + (found.length > 1 ? ' (' + p.province + ')' : '') + ', ' + p.code;
			}).join('; ') + (found.length > 3 ? '...' : '')) + (island ? ' ' + t('wholeIsland') : ''), true);
		});
	}

	function chooseAdmin(code) {
		state.adminCode = code;
		var spec = {};
		spec['admin' + state.adminLevel] = code;  // level 3: the code of the INE (a string of 5 digits)
		setRegion(mo.adminRegion(state.adminLevel, code), state.adminNames[code], spec, undefined, Number(state.adminLevel));
	}

	// The oceans and seas whose name contains the text (the sea areas of the IHO, Marine Regions), listed as 'name ·
	// area (MRGID)'; the answer of a search left behind (another mode chosen meanwhile) is left out
	function searchSeas() {
		regionNotice(t('searching'));
		mo.findSeas(state.seaText, 30).evaluate(function (fc, error) {
			if (state.mode !== 'sea') return;
			state.regionNotice = null;
			if (error) return regionFailed(error);
			state.seaNames = {};
			state.seaItems = fc.features.map(function (f) {
				var p = f.properties;
				state.seaNames[p.mrgid] = p.name;
				return {value: p.mrgid, label: p.name + ' · ' + bigNum(p.area_km2) + ' km² (MRGID ' + p.mrgid + ')'};
			});
			if (!state.seaItems.length) return regionNotice(t('noSea'), true);
			render();
		});
	}

	function chooseSea(mrgid) {
		state.seaId = mrgid;
		setRegion(mo.seaRegion([mrgid]), state.seaNames[mrgid], {sea: mrgid}, undefined, 'sea');
	}

	function chooseWdpa(id) {
		state.wdpaId = id;
		var label = state.wdpaNames[id];
		var load = loadRegion({wdpa_id: id});
		mo.wdpaGeometries([id]).evaluate(function (info, error) {
			if (!regionCame(load)) return;
			if (error) return regionFailed(error);
			setRegion(mo.wdpaRegion(info), label, {wdpa_id: id});
		});
	}

	// The value that a list of areas (ITEMS) shows chosen: ID, if the region of the panel is that one (KEY: its name in
	// areas.region) or it is loading; else null, the hint. With another region, a list that still showed it would not
	// tell when it is chosen again
	function chosenIn(items, key, id) {
		var spec = regionLoad && regionLoad.spec[key] !== undefined ? regionLoad.spec : state.regionSpec || {};
		return id !== null && spec[key] !== undefined && String(spec[key]) === String(id) &&
			items.some(function (i) { return i.value === id; }) ? id : null;
	}

	function regionWidgets() {
		var w = [];
		var modes = ['wdpa', 'admin', 'ecoregion', 'biome', 'island', 'sea', 'view', 'draw'].map(function (m) {
			return {value: m, label: t('mode_' + m)};
		});
		w.push(select(modes, state.mode, function (m) {
			state.mode = m;
			state.regionNotice = null;  // that of a search of another kind of region
			oneMap();  // the tools to draw are those of the map of the app
			drawing.setShown(m === 'draw');
			if (m === 'draw') drawing.setShape('polygon');
			render();
		}, '250px'));
		if (state.mode === 'wdpa') {
			var text = ui.Textbox({placeholder: t('searchHint'), value: state.wdpaText,
				onChange: function (v) { state.wdpaText = v; }, style: {width: '200px'}});
			w.push(row(text, button(t('search'), function () {
				state.wdpaText = text.getValue();
				searchWdpa();
			})));
			w.push(ui.Checkbox({label: t('ramsar'), value: state.ramsar, style: SMALL,
				onChange: function (v) { state.ramsar = v; }}));
			if (state.wdpaItems && state.wdpaItems.length) {
				wdpaSelect = ui.Select({items: state.wdpaItems, placeholder: t('chooseArea'),
					value: chosenIn(state.wdpaItems, 'wdpa_id', state.wdpaId),
					onChange: chooseWdpa, style: {width: '320px'}});
				w.push(wdpaSelect);
			}
		} else if (state.mode === 'admin') {
			var municipal = Number(state.adminLevel) === 3;  // the municipalities of Spain: no country to give
			var name = ui.Textbox({placeholder: t(municipal ? 'adminHint3' : 'adminHint'), value: state.adminText,
				onChange: function (v) { state.adminText = v; }, style: {width: '200px'}});
			var country = ui.Textbox({placeholder: t('countryHint'), value: state.adminCountry,
				onChange: function (v) { state.adminCountry = v; }, style: {width: '130px'}});
			w.push(select([1, 2, 3].map(function (n) { return {value: n, label: t('level' + n)}; }), state.adminLevel,
				function (v) {
				state.adminLevel = v;
				state.adminItems = null;
				state.regionNotice = null;
				render();
			}, '250px'));
			if (municipal) w.push(ui.Label(t('level3Help'), SMALL));
			w.push(municipal ? name : row(name, country));
			w.push(button(t('search'), function () {
				state.adminText = name.getValue();
				if (!municipal) state.adminCountry = country.getValue();
				searchAdmin();
			}));
			if (state.adminItems && state.adminItems.length) {
				w.push(ui.Select({items: state.adminItems, placeholder: t('chooseUnit'),
					value: chosenIn(state.adminItems, 'admin' + state.adminLevel, state.adminCode),
					onChange: chooseAdmin, style: {width: '320px'}}));
			}
		} else if (state.mode === 'island') {
			w.push(ui.Label(t('islandHelp'), SMALL));
		} else if (state.mode === 'sea') {
			w.push(ui.Label(t('seaHelp'), SMALL));
			var seaName = ui.Textbox({placeholder: t('seaHint'), value: state.seaText,
				onChange: function (v) { state.seaText = v; }, style: {width: '200px'}});
			w.push(row(seaName, button(t('search'), function () {
				state.seaText = seaName.getValue();
				searchSeas();
			})));
			if (state.seaItems && state.seaItems.length) {
				w.push(ui.Select({items: state.seaItems, placeholder: t('chooseSea'),
					value: chosenIn(state.seaItems, 'sea', state.seaId),
					onChange: chooseSea, style: {width: '320px'}}));
			}
		} else if (state.mode === 'ecoregion') {
			w.push(ui.Label(t('clickHelp'), SMALL));
		} else if (state.mode === 'biome') {
			w.push(ui.Label(t('biomeHelp'), SMALL));
		} else if (state.mode === 'view') {
			w.push(button(t('useView'), function () {
				var b = map.getBounds();
				setRegion(mo.bboxRegion(b, t('mapView')), t('mapView'), {bbox: b});
			}));
		} else {
			w.push(ui.Label(t('drawHelp'), SMALL));
			w.push(button(t('drawAgain'), function () {
				oneMap();
				drawing.layers().reset();
				drawing.setShape('polygon');
			}));
		}
		if (state.regionNotice) {
			w.push(ui.Label(state.regionNotice.text, {fontSize: '12px', color: state.regionNotice.error ? '#b00020' :
				'#555', whiteSpace: 'pre-wrap'}));
		}
		if (regionLoad) {  // also after a search or another kind of region: it goes on loading
			w.push(ui.Label(t('loadingRegion'), {fontSize: '12px', color: '#555'}));
		}
		if (state.region) {
			var area = state.info ? ' · ' + bigNum(km2(state.info.total)) + ' km²' : '';
			w.push(ui.Label(t('regionIs') + state.regionName + area, {fontSize: '12px', color: '#1a73e8'}));
			if (state.regionAdmin) {  // the credits of its data (FAO GAUL, IGN, Marine Regions) and their references
				var cited = mo.adminCredits(state.regionAdmin);
				cited.credits.forEach(function (c) { w.push(ui.Label(c, SMALL)); });
				cited.references.forEach(function (r) {
					w.push(ui.Label(t('references') + ': ' + r.citation, SMALL, r.url));
				});
			}
		}
		return w;
	}

	// Variable, period, filters -------------------------------------------------------------------------------------

	// The entry of what the panel computes: the variable of the catalog chosen, or, in the themes of the data of Earth
	// Engine (catalog.OTHER_THEMES), the data read (dataEntry)
	function entry() {
		return isData() ? dataEntry() : mo.byRef(state.ref);
	}

	// Whether the theme chosen is one of the data of Earth Engine outside the catalog: any image or collection by its
	// ID (earth_engine) or the GEE Community Catalog (community)
	function isData() {
		return mo.otherThemes().some(function (th) { return th.key === state.theme; });
	}

	// The number written in TEXT (a comma is a decimal point), null if empty, or an error naming WHAT
	function numberOf(text, what) {
		text = String(text === null || text === undefined ? '' : text).trim().replace(',', '.');
		if (!text) return null;
		if (isNaN(Number(text))) throw new Error(fmt(t('badNumber'), what, text));
		return Number(text);
	}

	// The bands of the data read that are checked to be combined, in the order of the data (jan to dec)
	function chosenBands() {
		var d = state.data;
		return d.bands.filter(function (b) { return d.chosen.indexOf(b) >= 0; });
	}

	// The entry of the data of Earth Engine of the panel (mo.customEntry: its ID read, band or the bands checked and
	// their reducer, use, scale, offset and unit), or, while it cannot be computed (no ID read, fewer than two bands
	// checked to combine, a scale or a unit that are not), one with the reason (problem), so that the panel can still be
	// drawn and ready() says what is missing
	function dataEntry() {
		var d = state.data;
		var several = d.combine === 'sum' || d.combine === 'mean';
		var band = several ? chosenBands() : d.band, first = several ? band[0] : d.band;
		try {
			if (!d.asset) throw new Error(t('readFirst'));
			if (several && band.length < 2) throw new Error(t('combineTwo'));
			return mo.customEntry({asset: d.asset, type: d.type, dated: d.dated, band: band,
				reducer: several ? d.combine : null, use: d.use, m: d.scales[first],
				scale: numberOf(d.scale, t('bandScale')), offset: numberOf(d.offset, t('bandOffset')), unit: d.unit});
		} catch (err) {
			return {custom: true, static: d.use === 'image', col: d.asset || '', band: band || '',
				reducer: several ? d.combine : null, m: d.scales[first] || 1, unit: '',
				problem: err.message || String(err)};
		}
	}

	// Reads the ID TEXT in Earth Engine (mo.assetInfo, asynchronous): its type, bands and their pixel size, and where
	// it comes from; the band, use and the rest of the panel are then those of what it is, and THEN(error, info) is
	// called, if given (the parameters applied: their band, scale... after the read)
	function readAsset(text, then) {
		var id = mo.assetId(text);
		if (!id) return message(t('readFirst'), true);
		var d = state.data;
		var at = run;  // a computation started after this read keeps its answer in the results panel
		d.text = id;
		d.reading = id;
		d.asset = null;
		d.error = null;
		render();
		mo.assetInfo(id, function (error, info) {
			if (state.data.reading !== id) return;  // another ID was read since
			d.reading = null;
			if (error) {
				d.error = error.message || String(error);  // under the ID too (dataWidgets), where it stays
				if (then) then(error);
				render();
				if (at === run) message(d.error, true);
				return;
			}
			['asset', 'type', 'dated', 'use', 'bands', 'scales', 'title', 'source', 'page', 'licence'].forEach(function (k) {
				d[k] = info[k] === undefined ? null : info[k];
			});
			d.band = info.bands[0] || null;
			d.combine = 'one';  // one band again, none checked to combine: those of another ID
			d.chosen = [];
			d.scale = d.offset = d.unit = '';  // Earth Engine does not say them (they are in the page of the dataset)
			if (then) then(null, info);
			render();
		});
	}

	// The theme and the dataset of the GEE Community Catalog (mo.communityThemes and mo.communityDatasets, from the
	// copy of its index in the app): choosing a dataset reads its ID
	function communityWidgets() {
		var d = state.data;
		var w = [header(t('communityTheme'))];
		w.push(ui.Select({items: mo.communityThemes(state.lang).map(function (th) {
			return {value: th.theme, label: th.name + ' (' + th.datasets + ')'};
		}), placeholder: t('communityTheme'), value: d.communityTheme, onChange: function (v) {
			d.communityTheme = v;
			d.communityId = null;
			render();
		}, style: {width: '320px'}}));
		if (d.communityTheme) {
			w.push(header(t('dataset')));
			w.push(ui.Select({items: mo.communityDatasets(d.communityTheme).map(function (r) {
				return {value: r.id, label: r.title + ' · ' + t('type_' + r.type)};
			}), placeholder: t('chooseDataset'), value: d.communityId, onChange: function (id) {
				d.communityId = id;
				readAsset(id);
			}, style: {width: '320px'}}));
		}
		var c = mo.CATALOG.community || {};
		w.push(ui.Label(fmt(t('communityNote'), c.date || ''), SMALL, c.site));
		return w;
	}

	// The data of Earth Engine by its ID: the ID and Read, then what it is (title, source, licence and page), its band,
	// its use (images with dates or a fixed image), the scale and offset of its stored values and their unit
	// The search of the Earth Engine data catalog (its copy in catalog.js: without Earth Engine): the collections with
	// data in the years of the period, the images (fixed) whatever their dates; the dataset chosen is read as an ID written
	function catalogWidgets() {
		var w = [header(t('catalogSearch'))];
		var box = ui.Textbox({placeholder: t('catalogHint'), value: state.catalogText,
			onChange: function (v) { state.catalogText = v; }, style: {width: '250px'}});
		w.push(row(box, button(t('search'), function () {
			var years = state.period.map(function (d) { return Number(String(d).slice(0, 4)); });
			state.catalogFound = mo.searchCatalog(box.getValue(), years[0], years[1], 30);
			render();
		})));
		var found = state.catalogFound;
		if (found && !found.length) w.push(ui.Label(t('catalogNone'), SMALL));
		if (found && found.length) {
			w.push(ui.Label(fmt(t('catalogFound'), found.length), SMALL));
			w.push(select(found.map(function (d) {
				return {value: d.id, label: d.title + ' (' + (d.first || '?') + '-' + (d.last || '…') + ')'};
			}), null, function (v) {
				state.data.text = v;
				readAsset(v);
			}, '330px'));
		}
		return w;
	}

	function dataWidgets() {
		var d = state.data;
		var w = state.theme === 'community' ? communityWidgets() : state.theme === 'earth_engine' ? catalogWidgets() : [];
		w.push(header(t('assetId')));
		var id = ui.Textbox({placeholder: t('assetHint'), value: d.text, onChange: function (v) { d.text = v; },
			style: {width: '250px'}});
		w.push(row(id, button(t('read'), function () { readAsset(id.getValue()); })));
		if (d.reading) return w.concat([ui.Label(t('reading'), SMALL)]);
		if (d.error) return w.concat([ui.Label(d.error, {fontSize: '12px', color: '#b00020', whiteSpace: 'pre-wrap'})]);
		if (!d.asset) return w.concat([ui.Label(t('readFirst'), SMALL)]);
		var source = {};
		source[mo.DATA_CATALOG] = 'src_data';
		source[mo.COMMUNITY_CATALOG] = 'src_community';
		source[mo.EE_ASSET] = 'src_asset';
		w.push(ui.Label([d.title, t(source[d.source] || 'src_asset'), t('type_' + d.type),
			d.licence ? t('licence') + ': ' + d.licence : t('licenceInPage')].join(' · '), SMALL));
		if (d.page) w.push(ui.Label(t('datasetPage'), {fontSize: '12px', margin: '0 8px'}, d.page));
		// one band, or several combined on each pixel (their sum or mean: band_reducer in the package)
		if (d.bands.length > 1 || d.combine !== 'one') {
			w.push(row(ui.Label(t('combine')), select(['one', 'sum', 'mean'].map(function (x) {
				return {value: x, label: t('combine_' + x)};
			}), d.combine, function (v) {
				if (v !== 'one' && !d.chosen.length && d.band) d.chosen = [d.band];  // the band chosen, then the others
				d.combine = v;
				render();
			}, '220px')));
		}
		if (d.combine === 'one') {
			w.push(row(ui.Label(t('band')), select(d.bands.map(function (b) {
				return {value: b, label: b + ' · ' + num(d.scales[b]) + ' m'};
			}), d.band, function (v) {
				// the scale, offset and unit are those of each band (bio01 of WorldClim is stored in tenths of a degree,
				// bio12 in mm): empty again, as the QGIS plugin fills them from the record of the band, which the app
				// cannot read
				if (v !== d.band) d.scale = d.offset = d.unit = '';
				d.band = v;
				render();
			}, '220px')));
		} else {
			// the bands to combine, with their pixel size: the scale, offset and unit are those of all of them
			w.push(ui.Label(t('bands'), SMALL));
			d.bands.forEach(function (b) {
				w.push(check(b + ' · ' + num(d.scales[b]) + ' m', d.chosen.indexOf(b) >= 0, function (v) {
					d.chosen = d.chosen.filter(function (x) { return x !== b; });
					if (v) d.chosen.push(b);
					render();
				}));
			});
			var chosen = chosenBands();
			var sizes = chosen.map(function (b) { return Number(d.scales[b]); });
			if (sizes.some(function (s) { return s !== sizes[0]; })) {  // combined on the pixels of the first band
				w.push(ui.Label(fmt(t('combineScales'), num(sizes[0])), {fontSize: '12px', color: '#b06000'}));
			}
			w.push(ui.Label(t('combineNote'), SMALL));
		}
		var use = select(['collection', 'image'].map(function (x) { return {value: x, label: t('use_' + x)}; }),
			d.dated ? d.use : 'image', function (v) {
				d.use = v;
				render();
			}, '220px');
		// an image has no dates, nor have the tiles of a collection of them (a DEM): only their mosaic, a fixed image
		use.setDisabled(!d.dated);
		w.push(row(ui.Label(t('useAs')), use));
		function field(key, hint, width) {
			return ui.Textbox({placeholder: hint, value: d[key], onChange: function (v) { d[key] = v.trim(); },
				style: {width: width}});
		}
		w.push(row(ui.Label(t('bandScale')), field('scale', '1', '70px'), ui.Label(t('bandOffset')),
			field('offset', '0', '70px')));
		w.push(row(ui.Label(t('unit')), field('unit', t('unitHint'), '180px')));
		w.push(ui.Label(t('bandNote'), SMALL));
		if (d.use === 'image' || !d.dated) w.push(ui.Label(t('staticNote'), SMALL));
		return w;
	}

	// The entries of the variable menu: those of THEME (a key of catalog.THEMES; all of them without it), without RBR
	// and RdNBR, which compare two periods (Burn severity)
	function variableItems(theme) {
		return mo.variables().filter(function (e) {
			return !e.two_periods && (!theme || e.theme === theme);
		}).sort(function (a, b) {
			return a.index < b.index ? -1 : a.index > b.index ? 1 : a.sensor < b.sensor ? -1 : a.sensor > b.sensor ? 1 :
				a.ref - b.ref;
		}).map(function (e) {
			var others = mo.otherNames(e.index);  // «LSWI (= NDMI, NDII)»: the search of the menu finds it by them too
			return {value: e.ref, label: [e.index + (others.length ? ' (= ' + others.join(', ') + ')' : ''), e.sensor,
				e.m + ' m', mo.colLabel(e.col)].join(' · ')};
		});
	}

	// The theme KEY ('all': every variable): its variables in the menu, and the first of them if the one chosen is not
	// one of them; the themes of the data of Earth Engine have no variables (dataWidgets)
	function setTheme(key) {
		var fire = themeHas('burn_severity');
		state.theme = key;
		// the section Fire, in every theme: unfolded in a theme of its own (burn_severity), folded when leaving it, as the
		// group of the QGIS plugin (show_analyses)
		if (themeHas('burn_severity') !== fire) state.open.fire = !fire;
		if (isData()) return render();
		var items = variableItems(key === 'all' ? null : key);
		if (items.length && !items.some(function (i) { return i.value === state.ref; })) return setVariable(items[0].value);
		// the variable stays (and the pixel filters chosen for it), but its only metric (SCF, CF) again: the themes of the
		// data of Earth Engine let the metrics change meanwhile
		var only = mo.byRef(state.ref).metric;
		if (only) state.mapMetric = state.stepMetric = state.trendMetric = state.animMetric = only;
		render();
	}

	// Whether the theme chosen has the analysis NAME of its own (e.g. burn_severity, of the fires)
	function themeHas(name) {
		return state.theme === 'all' || mo.themes().some(function (th) {
			return th.key === state.theme && (th.analyses || []).indexOf(name) >= 0;
		});
	}

	// Whether the variable of the entry E has one value per year: the snow melt-out day, or one image per year (GPP, NPP)
	function oneAYear(e) {
		return mo.isMelt(e.metric) || mo.isYearly(e);
	}

	// The STEPS of a list that the variable chosen takes: only the annual one with one value per year (oneAYear)
	function stepsOf(steps) {
		return oneAYear(entry()) ? steps.filter(function (x) { return x === 'annual'; }) : steps;
	}

	function setVariable(ref) {
		var before = entry();
		state.ref = ref;
		var e = entry();
		var fixed = mo.fixedFilters(e);  // the SCF: clouds and water, always
		if (fixed && !state.chosenQuality) {
			// the filters chosen, those of the right axis of a profile (otherQuality): with that of what the variable
			// before measures back on, unchecked only because of it (the snow of the NDSI), as the QGIS plugin keeps it
			state.chosenQuality = JSON.parse(JSON.stringify(state.quality));
			mo.FILTERS.forEach(function (f) {
				if (before && mo.measures(f, before)) state.chosenQuality[f] = true;
			});
		}
		if (!fixed) state.chosenQuality = null;
		var mode = (state.quality.water === 'qa' || state.quality.water === 'permanent') ? state.quality.water : null;
		mo.FILTERS.forEach(function (f) {
			state.quality[f] = fixed ? fixed.indexOf(f) >= 0 : !mo.measures(f, e);
		});
		if (mode && state.quality.water === true) state.quality.water = mode;  // the water chosen stays
		// its only metric (SCF), also of each frame of the animation
		if (e.metric) state.mapMetric = state.stepMetric = state.trendMetric = state.animMetric = e.metric;
		if (e.static) state.areaStep = 'none';  // a fixed layer: a table of the whole period, without its select
		if (oneAYear(e)) {  // the snow melt-out day, the GPP and the NPP: one value per year (composite.check_step)
			state.step = state.trendStep = state.animStep = state.recoveryStep = 'annual';
			if (state.areaStep !== 'none') state.areaStep = 'annual';
			if (state.temporal !== 'period' && state.temporal !== 'annual') state.temporal = 'period';
		}
		render();
	}

	// services._ylabel: title of the y axis of the charts of the entry E (with the statistic STAT of the region, and the
	// metric between the years INTERANNUAL of a profile by day of the year): the name of the variable and its unit, if it
	// has one ('NDVI', 'LST [°C]', 'Snow Cover Frequency (SCF) [%]'); of a coefficient of variation, its name
	function axisTitle(e, metric, stat, interannual) {
		var unit = unitText(e, metric, interannual || null, stat);
		if ((!e.static && (mo.isCv(metric) || mo.isCv(interannual))) || mo.isCv(stat)) {
			return (t('cvAxis') + ' ' + (unit || '')).trim();
		}
		if (metric === 'count') return t('validAxis');  // of images with a value, not of the variable
		var label = axisName(e);
		return !unit || unit === '[unitless]' || unit === '[1]' ? label : (label + ' ' + unit).trim();
	}

	// services._axis_name: the axis title of the catalog, else the index, or the band of the data by their ID
	function axisName(e) {
		if (!e.custom) return e.axis || e.index;
		return [mo.bandText(e), e.terrain].filter(Boolean).join(' ');
	}

	// The unit of the values of the entry E aggregated with METRIC as the titles show it: that of the catalog, or that
	// given for the data of Earth Engine, in UDUNITS, between brackets as those of the catalog ('[mm]', services._ylabel).
	// A fixed layer has no metric (services.make_spec: none for an image), whatever the select greyed out holds: the
	// mosaic of a collection of rates per month is still a rate, not their sum
	function unitText(e, metric, interannual, stat) {
		var unit = mo.unitOf(e, e.static ? null : metric, e.static ? null : interannual, stat);
		return e.custom && unit && unit.charAt(0) !== '[' ? '[' + unit + ']' : unit;
	}

	// The select of the metric of the images, fixed at the only metric of the variable if it has one (SCF: the mean),
	// greyed out also for the fixed layers without dates (elevation, slope)
	// The key of the note under the variable E with a single metric: the SCF of Landsat or Sentinel-2 (the same
	// rules) or of MODIS, the snow cover days or the cloud frequency, or null
	function variableNote(e) {
		if (!e.metric) return null;
		if (e.index === 'SCF') return e.sensor === 'Modis' ? 'scfModisNote' : 'scfNote';
		return {SCD: 'scdNote', SMOD: 'smodNote', CF: 'cfNote'}[e.index] || null;
	}

	function metricSelect(value, onChange) {
		var only = entry().metric;
		// the only metric of a variable that the list of the others has not (the days of the snow cover days)
		var all = metricsOf(entry()), metrics = all.concat(only && all.indexOf(only) < 0 ? [only] : [])
			.map(function (m) { return {value: m, label: metricName(m)}; });
		var s = select(metrics, only || value, onChange);
		s.setDisabled(Boolean(only) || Boolean(entry().static));
		return s;
	}

	// Greys out the widgets W and those of their panels (the options of the dates, for a fixed layer); returns W
	function disable(w) {
		w.forEach(function (x) {
			if (typeof x.widgets === 'function') x.widgets().forEach(function (y) { disable([y]); });
			else if (typeof x.setDisabled === 'function') x.setDisabled(true);
		});
		return w;
	}

	function variableWidgets() {
		var e = entry();
		// the themes of the catalog, then those of the data of Earth Engine outside it (as services.themes)
		var themes = mo.themes().concat(mo.otherThemes()).map(function (th) {
			return {value: th.key, label: th[state.lang] || th.en};
		});
		var w = [header(t('theme')), select(themes.concat([{value: 'all', label: t('allThemes')}]), state.theme,
			setTheme, '320px')];
		if (isData()) {
			w = w.concat(dataWidgets());
		} else {
			w.push(header(t('variable')));
			w.push(select(variableItems(state.theme === 'all' ? null : state.theme), state.ref, setVariable, '320px'));
			var name = state.lang === 'en' ? e.vname_en : e.vname;
			w.push(ui.Label([name, e.unit, (state.lang === 'en' ? 'pixel ' : 'píxel ') + e.m + ' m', e.dr, e.ft]
				.filter(function (x) { return x; }).join(' · '), SMALL));
			var note = variableNote(e);  // how the variables with a single metric are computed
			if (note) w.push(ui.Label(t(note), SMALL));
			if (e.static) w.push(ui.Label(t('staticNote'), SMALL));
			if (mo.isCategorical(e)) w.push(ui.Label(t('categoricalNote'), SMALL));
		}
		var dates = [header(t('period'))];  // greyed out for a fixed layer without dates (elevation, slope)
		dates.push(row(box(state.period[0], function (v) { state.period[0] = v.trim(); }), ui.Label(t('to')),
			box(state.period[1], function (v) { state.period[1] = v.trim(); })));
		dates.push(check(t('season'), state.seasonOn, function (v) {
			state.seasonOn = v;
			render();
		}));
		if (state.seasonOn) {
			dates.push(row(box(state.season[0], function (v) { state.season[0] = v.trim(); }, '70px'), ui.Label(t('to')),
				box(state.season[1], function (v) { state.season[1] = v.trim(); }, '70px')));
		}
		dates.push(check(t('compare'), state.compareOn, function (v) {
			state.compareOn = v;
			render();
		}));
		if (state.compareOn) {
			dates.push(row(ui.Label(t('other') + ':'), box(state.other[0], function (v) { state.other[0] = v.trim(); }),
				ui.Label(t('to')), box(state.other[1], function (v) { state.other[1] = v.trim(); })));
			// the map in standardized anomalies (services.compare_map with z)
			dates.push(check(t('zMap'), state.zOn, function (v) {
				state.zOn = v;
				render();
			}));
			if (state.zOn) {  // against the line of the reference years (services.compare_map with detrend)
				dates.push(check(t('zDetrend'), state.zDetrend, function (v) { state.zDetrend = v; }));
			}
			if (state.zOn) {  // only its significant pixels: the false discovery rate of Benjamini-Hochberg
				dates.push(row(check(t('zFdr'), Boolean(state.zFdr), function (v) {
					state.zFdr = v ? (String(state.zFdrQ || '').trim() || '0.1') : null;  // checked by mo.checkFdr
				}), box(state.zFdrQ, function (v) {
					state.zFdrQ = v;
					if (state.zFdr) state.zFdr = v;
				}, '50px')));
			}
		}
		var datedWhere = state.whereOn && !mo.byRef(whereRef()).static;  // its period is that of the panel
		return w.concat(e.static && !datedWhere ? disable(dates) : dates);
	}

	// The filters of the pixels of the variable (Remove pixels with): fixed ones (the SCF) all of them greyed out, those
	// always on checked, and a warning for each one that removes what the variable measures
	function filterWidgets() {
		var e = entry();
		var w = [header(t('filters'))];
		var fixed = mo.fixedFilters(e);
		var available = mo.filters(e, {clouds: true, water: true, snow: true, aerosols: true});
		mo.FILTERS.forEach(function (f) {
			if (f === 'water' && !fixed && available.water) {  // three states: the flags of the QA band, the
				// permanent water of the JRC Global Surface Water (that of the burn severity by default) or none
				var mode = mo.waterMode(state.quality, state.analysis === 'burn_severity');
				w.push(row(ui.Label(t('water') + ':', {margin: '12px 4px 0 8px'}), select(['qa', 'permanent', 'off'].map(
					function (m) { return {value: m, label: t('water_' + m)}; }), mode, function (m) {
					state.quality.water = m === 'off' ? false : m;
					render();
				}, '230px')));
				return;
			}
			var c = check(t(f), state.quality[f] && available[f], function (v) {
				state.quality[f] = v;
				render();
			});
			c.setDisabled(Boolean(fixed) || !available[f]);
			w.push(c);
		});
		if (fixed) w.push(ui.Label(e.custom ? t('customFilters') : t('fixedFilters'), SMALL));
		if (e.sensor === 'Sentinel-2') {
			w.push(check(t('cloudScore'), state.quality.cloud_score !== null, function (v) {
				state.quality.cloud_score = v ? 0.6 : null;
			}));
		}
		if (mo.SNOW_NDSI[e.sensor] && !fixed && (mo.MEASURES.water || []).indexOf(e.index) < 0) {  // sensors.snow_ndsi_of
			var ndsiBox = check(fmt(t('snowNdsi'), state.quality.snow_ndsi || mo.SNOW_NDSI_DEFAULT),
				Boolean(state.quality.snow_ndsi), function (v) {
					state.quality.snow_ndsi = v ? (state.quality.snow_ndsi || mo.SNOW_NDSI_DEFAULT) : null;
				});
			ndsiBox.setDisabled(!(state.quality.snow && available.snow));
			w.push(ndsiBox);
		}
		if (!e.custom && !mo.noViewZenith(e)) {  // the daily surface reflectance of MODIS (sensors.VIEW_ZENITH)
			var zenith = mo.viewZenithOf(e, state.quality);  // null: off
			var degrees = box(String(zenith === null ? mo.VIEW_ZENITH_DEFAULT : zenith), function (text) {
				try {
					var v = mo.viewZenith({view_zenith: text});
					if (typeof v !== 'number') throw new Error();
					state.quality.view_zenith = v;
				} catch (err) {  // not a number of degrees: the one it had
					degrees.setValue(String(mo.viewZenithOf(e, state.quality) || mo.VIEW_ZENITH_DEFAULT), false);
				}
			}, '50px');
			degrees.setDisabled(zenith === null);
			w.push(row(check(t('viewZenith'), zenith !== null, function (v) {
				state.quality.view_zenith = v ? Number(degrees.getValue()) || mo.VIEW_ZENITH_DEFAULT : false;
				degrees.setDisabled(!v);
			}), degrees));
		}
		if (!mo.noTopographic(e)) {  // the surface reflectance of Landsat (sensors.TOPOGRAPHIC)
			w.push(check(t('topographic'), Boolean(state.quality.topographic), function (v) {
				state.quality.topographic = v;
			}));
		}
		if (!mo.noHarmonize(e)) {  // Landsat 5 and 7 as Landsat 8 and 9 (sensors.HARMONIZE)
			w.push(check(t('harmonize'), Boolean(state.quality.harmonize), function (v) {
				state.quality.harmonize = v;
			}));
		}
		if (e.sensor === 'Landsat' && !e.custom) {  // Landsat 7 after 2003 (sensors.LANDSAT7): all, in the steps seen in part or in the gap
			var which = select([{value: 'all', label: t('landsat7All')}, {value: 'fill', label: t('landsat7Fill')},
				{value: 'gap', label: t('landsat7Gap')}], mo.landsat7Mode(state.quality) || 'all', function (v) {
				if (state.quality.landsat7) state.quality.landsat7 = v === 'all' ? true : v;
			}, '300px');
			which.style().set({margin: '0 0 0 24px', shown: Boolean(state.quality.landsat7)});
			w.push(check(t('landsat7'), Boolean(state.quality.landsat7), function (v) {
				state.quality.landsat7 = v ? (which.getValue() === 'all' ? true : which.getValue()) : false;
				which.style().set('shown', v);
			}));
			w.push(which);
		}
		mo.conflicts(e, state.quality).forEach(function (f) {
			w.push(ui.Label(fmt(t('conflict'), t(f)), {fontSize: '12px', color: '#b06000'}));
		});
		return w;
	}

	// Only the pixels where: a condition on a variable, between two values or, of a categorical layer, some classes
	function whereWidgets() {
		var w = helpHeader(t('whereHeader'), 'where',
			['Conceptos#filtrar-el-área-de-estudio', 'Concepts#filtering-the-study-area']);
		w.push(check(t('whereOn'), state.whereOn, function (v) {
			state.whereOn = v;
			render();
		}));
		if (state.whereOn) {
			w.push(select(variableItems(), whereRef(), function (ref) {
				state.whereRef = ref;
				render();
			}, '320px'));
			var we = mo.byRef(whereRef());
			if (mo.isCategorical(we)) {  // its classes to keep or to leave out, by their codes (found by their names)
				w.push(row(select([{value: 'classes', label: t('whereKeep')}, {value: 'exclude', label: t('whereExclude')}],
					state.whereKeep, function (v) { state.whereKeep = v; }, '200px'),
					ui.Textbox({placeholder: t('whereCodes'), value: state.whereCodes, style: {width: '120px'},
						onChange: function (v) { state.whereCodes = v.trim(); }})));
				var found = ui.Label('', SMALL);
				var search = ui.Textbox({placeholder: t('whereFind'), value: state.whereFind, style: {width: '200px'},
					onChange: function (v) {
						state.whereFind = v;
						var hits = v ? mo.findClasses(we, v, 12, state.lang) : [];
						found.setValue(hits.length ? fmt(t('whereFound'), hits.map(function (c) {
							return c.code + ' ' + c.name;
						}).join('; ')) : '');
					}});
				w.push(search);
				w.push(found);
				if (we.classes === 'biomes') {  // few: all of them, with their codes
					w.push(ui.Label(mo.layerClasses(we, state.lang).map(function (c) {
						return c.code + ' ' + c.name;
					}).join('; '), SMALL));
				}
				w.push(ui.Label(t('whereClassNote'), SMALL));
			} else {
				w.push(row(ui.Label(t('between')), box(state.whereMin, function (v) { state.whereMin = v.trim(); }, '70px'),
					ui.Label(t('and')), box(state.whereMax, function (v) { state.whereMax = v.trim(); }, '70px'),
					ui.Label(we.unit || '')));
				w.push(ui.Label(t('whereNote'), SMALL));
			}
		}
		return w;
	}

	// The variable of the condition of «Only the pixels where»: by default the elevation of the Copernicus DEM
	function whereRef() {
		if (state.whereRef === null) {
			state.whereRef = mo.variables().filter(function (e) {
				return e.index === 'ELEVATION';
			}).map(function (e) { return e.ref; })[0];
		}
		return state.whereRef;
	}

	// services.make_spec(where=...): the condition of «Only the pixels where», with PERIOD (default: that of the
	// panel) when its variable has dates (the same pixels for every step and for the other period of a comparison;
	// for a fire, the period before it); null if off
	function whereArgs(period) {
		period = period || state.period;
		var lc = landcoverArgs();
		if (!state.whereOn) return lc ? [lc] : null;
		var c = {ref: whereRef()};
		var we = mo.byRef(c.ref);
		if (mo.isCategorical(we)) {  // its classes to keep or to leave out (checked now, as the package does)
			if (!state.whereCodes) throw new Error(t('noCodes'));
			c[state.whereKeep] = mo.checkClasses(we, state.whereCodes, state.whereKeep);
			return lc ? [c, lc] : [c];
		}
		[['min', state.whereMin], ['max', state.whereMax]].forEach(function (x) {
			var text = String(x[1] || '').replace(',', '.');
			if (!text) return;
			if (isNaN(Number(text))) throw new Error(fmt(t('badLimit'), x[1]));
			c[x[0]] = Number(text);
		});
		if (c.min === undefined && c.max === undefined) throw new Error(t('noLimit'));
		if (!mo.byRef(c.ref).static) {
			checkPeriod(period);
			c.period = period.slice();
		}
		return lc ? [c, lc] : [c];
	}

	// The year of the land cover map chosen: the one chosen if the map has it, otherwise its default (its last one; for
	// Dynamic World, the last whole year)
	function landcoverYear() {
		var m = mo.landcoverMap(state.landcoverMap);
		if (mo.landcoverYears(m).indexOf(state.landcoverYear) < 0) state.landcoverYear = mo.landcoverDefaultYear(m);
		return state.landcoverYear;
	}

	// The land cover condition of where of the land cover mask (landcover.py), or null if it is off
	function landcoverArgs() {
		if (!state.landcoverOn) return null;
		var chosen = state.landcoverChosen[state.landcoverUse], out = {landcover: state.landcoverMap, year: landcoverYear()};
		if (!chosen.length) throw new Error(t('noLandcover'));
		out[state.landcoverUse] = chosen.slice();
		return out;
	}

	// The land covers CHOSEN of the map M once ITEM, a broad land cover (its key) or a class of the map (its code), is
	// checked (ON) or not: a broad land cover has all its classes, and without one of them it is the others
	function landcoverToggle(m, chosen, item, on) {
		var key = typeof item === 'number' ? m.classes[String(item)] : item, all = mo.landcoverCodes(m, [key]);
		var mine = chosen.indexOf(key) >= 0 ? all : all.filter(function (c) { return chosen.indexOf(c) >= 0; });
		var out = chosen.filter(function (k) { return k !== key && all.indexOf(k) < 0; });
		if (typeof item !== 'number') return on ? out.concat([key]) : out;
		mine = mine.filter(function (c) { return c !== item; }).concat(on ? [item] : []);
		return out.concat(mine.length === all.length ? [key] : mine.sort(function (a, b) { return a - b; }));
	}

	// The map KEY of the mask: the codes chosen are classes of the map before (10 is another class in another map), so
	// only the broad land covers stay
	function setLandcoverMap(key) {
		if (key === state.landcoverMap) return;
		state.landcoverMap = key;
		['exclude', 'classes'].forEach(function (use) {
			state.landcoverChosen[use] = state.landcoverChosen[use].filter(function (k) { return typeof k !== 'number'; });
		});
	}

	// The land cover mask, in Pixel filters: unfolds when checked, with the map, its year and the broad land covers,
	// each with the classes of the map in it, to leave out of every result, or the only ones to keep (a condition of
	// where, see landcoverArgs)
	function landcoverWidgets() {
		var w = [header(t('landcoverHeader')), check(t('landcoverOn'), state.landcoverOn, function (v) {
			state.landcoverOn = v;
			render();
		})];
		if (!state.landcoverOn) return w;
		var maps = mo.landcoverMaps().map(function (m) {
			return {value: m.key, label: [m.name, m.m + ' m', m.coverage].join(' · ')};
		});
		w.push(select(maps, state.landcoverMap, function (key) {
			setLandcoverMap(key);
			render();
		}, '320px'));
		var m = mo.landcoverMap(state.landcoverMap);
		var years = mo.landcoverYears(m).slice().reverse().map(function (y) { return {value: y, label: String(y)}; });
		w.push(row(ui.Label(t('landcoverYear')), select(years, landcoverYear(), function (y) {
			state.landcoverYear = Number(y);
		}, '90px')));
		w.push(select([{value: 'exclude', label: t('landcoverLeaveOut')}, {value: 'classes', label: t('landcoverKeepOnly')}],
			state.landcoverUse, function (v) {
				state.landcoverUse = v;
				render();
			}, '320px'));
		w.push(check(t('landcoverEach'), state.landcoverEach, function (v) {
			state.landcoverEach = v;
			render();
		}));
		var use = state.landcoverUse, chosen = state.landcoverChosen[use];
		function toggle(item) {
			return function (v) {
				state.landcoverChosen[use] = landcoverToggle(m, state.landcoverChosen[use], item, v);
				render();  // a broad land cover and its classes change together
			};
		}
		mo.landcoverClasses().forEach(function (c) {
			var codes = mo.landcoverCodes(m, [c.key]);  // the classes of the map in it, e.g. «Water (511, 512, ...)»
			var some = codes.filter(function (k) { return chosen.indexOf(k) >= 0; });  // only these ones of its classes
			w.push(check((c[state.lang] || c.en) + (codes.length ? ' (' + codes.join(', ') + ')' : '') +
				(some.length ? ': ' + fmt(t('landcoverOnly'), some.join(', ')) : ''), chosen.indexOf(c.key) >= 0, toggle(c.key)));
			if (state.landcoverEach && codes.length > 1) codes.forEach(function (k) {
				var each = check(k + ' ' + m.names[String(k)], chosen.indexOf(c.key) >= 0 || some.indexOf(k) >= 0, toggle(k));
				each.style().set({margin: '0 0 2px 28px', fontSize: '12px'});
				w.push(each);
			});
		});
		w.push(ui.Label(t('landcoverNote'), SMALL, mo.CATALOG.about.manual + (state.lang === 'en' ?
			'/Concepts#land-cover-mask' : '/Conceptos#máscara-de-usos-del-suelo')));
		return w;
	}

	// The text of the condition for the titles, e.g. «ELEVATION ≥ 1500»
	function whereText() {
		var lc = state.landcoverOn && state.landcoverChosen[state.landcoverUse].length ?
			mo.landcoverShort(landcoverArgs(), state.lang) : null;
		if (!state.whereOn) return lc;
		var e = mo.byRef(whereRef());
		if (mo.isCategorical(e)) {  // e.g. «BIOME (RESOLVE) is 12 Mediterranean Forests, Woodlands & Scrub»
			var c = {ref: e.ref};
			c[state.whereKeep] = state.whereCodes;
			return mo.classText(c, state.lang) + (lc ? ', ' + lc : '');
		}
		var parts = [];
		if (state.whereMin) parts.push('≥ ' + state.whereMin);
		if (state.whereMax) parts.push('≤ ' + state.whereMax);
		// an angle across the north (ASPECT from 315 to 45): from min to 360 or from 0 to max
		var join = mo.acrossZero(e, state.whereMin, state.whereMax) ? (state.lang === 'es' ? ' o ' : ' or ') : ' ';
		return e.index + ' ' + parts.join(join) + (e.unit ? ' ' + e.unit : '') + (lc ? ', ' + lc : '');
	}

	// Checks and specs ----------------------------------------------------------------------------------------------

	// The period P checked: days that exist (mo.isDate: not 2025-02-30, as the Python package), the end not before the
	// start, said in the language of the panel
	function checkPeriod(p) {
		p.forEach(function (d) {
			if (!mo.isDate(d)) throw new Error(fmt(t('badDate'), d));
		});
		if (p.length === 2 && p[1] < p[0]) throw new Error(fmt(t('endBeforeStart'), p[0], p[1]));
	}

	// The spec of the variable over PERIOD (default: the period), or an Error with what is wrong; in the themes of
	// the data of Earth Engine, the spec of their entry (dataEntry), without pixel filters (they keep their own mask);
	// with WHERE, those conditions too (of the control ring)
	function specOf(period, metric, ref, where) {
		period = period || state.period;
		checkPeriod(period);
		var season = null;
		if (state.seasonOn) {
			state.season.forEach(function (d) { if (!mo.isMonthDay(d)) throw new Error(fmt(t('badDate'), d)); });
			season = state.season.slice();
		}
		var e = ref ? null : entry();
		if (e && e.problem) throw new Error(e.problem);
		var what = e && e.custom ? {entry: e, quality: {}} : {ref: ref || state.ref, quality: qualityFor(ref || state.ref)};
		var s = mo.spec({ref: what.ref, entry: what.entry, period: period.slice(), season: season, quality: what.quality,
			metric: metric || (e && e.metric) || 'mean',  // that of a variable with only one (the days of the SCD)
			where: ref ? null : where ? (whereArgs() || []).concat(where) : whereArgs()});
		mo.windows(s.period, s.season);
		if (!ref) mo.used(s);  // the data of the values of the result, under it
		return s;
	}

	// The warnings of the entry E and of the variable of where when their formula is calibrated only for some waters (the
	// Chl-a of Sentinel-2, and that of MODIS) and the place is not inside them: INSIDE, from mo.inValidAreas, with the
	// open_sea of mo.openSea (none: not known, warned)
	function noteValidAreas(e, inside) {
		var where = state.whereOn ? mo.byRef(whereRef()) : null;
		[[e, ''], [where, 'where, the condition on ']].forEach(function (x) {
			var text = mo.validAreaWarning(x[0] && !x[0].custom ? x[0] : null, x[0] && (inside || {})[mo.openSeaOnly(x[0]) ? 'open_sea' : String(x[0].ref)]);
			if (text) mo.noteWarning((x[1] ? x[1] + x[0].index + ' (' + x[0].sensor + '): ' : '') + text, 'ValidArea');
		});
	}

	// Whether the entry E or the variable of where is made for the open sea (the Chl-a of MODIS), so that the computation needs to
	// know if the place is there (mo.openSea)
	function needsOpenSea(e) {
		return mo.openSeaOnly(e) || Boolean(state.whereOn && mo.openSeaOnly(mo.byRef(whereRef())));
	}

	// The region checked for the entry E (and that the data of Earth Engine of the panel can be computed): true, or
	// false after showing why not
	function ready(e) {
		if (e.problem) {
			message(e.problem, true);
			return false;
		}
		if (regionWaits()) return false;
		if (!state.region || !state.info) {
			message(t('noRegion'), true);
			return false;
		}
		var area = km2(state.info.total);
		// a large area: only with coarse data (MODIS, the climate), on pixels of 1 to 10 km (mo.defaultScale)
		if (area > LIMITS.maxAreaKm2 && Number(e.m) < LIMITS.largeM) {
			message(fmt(t('largeOnly'), bigNum(area), bigNum(LIMITS.maxAreaKm2), LIMITS.largeM), true);
			return false;
		}
		if (area > LIMITS.maxLargeAreaKm2) {
			message(fmt(t('tooBig'), bigNum(area), bigNum(LIMITS.maxLargeAreaKm2)), true);
			return false;
		}
		var sea = mo.seaWarning(state.regionSpec, e);  // a variable of the land over a sea: a warning with the result
		if (sea) mo.noteWarning(sea);
		// a formula calibrated only for some waters (the Chl-a of Sentinel-2, that of MODIS) outside them
		if (needsOpenSea(e) && state.validAreas && state.validAreas.open_sea === undefined) {
			throw {openSea: {region: state.region, valid: state.validAreas}};  // guarded asks for it, and computes again
		}
		noteValidAreas(e, state.validAreas);
		if (e.sensor === 'Sentinel-2' && area > LIMITS.s2AreaKm2) {
			message(fmt(t('s2TooBig'), bigNum(LIMITS.s2AreaKm2), bigNum(area)), true);
			return false;
		}
		// the same images given by their ID (COPERNICUS/S2_SR_HARMONIZED) cost as much, and so do those of any other
		// collection with pixels as fine (Sentinel-1); a fixed image is a single mosaic, as the elevation
		if (e.custom && !e.static && Number(e.m) <= LIMITS.fineM && area > LIMITS.s2AreaKm2) {
			message(fmt(t('fineTooBig'), mo.entryName(e), num(Number(e.m)), LIMITS.fineM, bigNum(LIMITS.s2AreaKm2),
				bigNum(area)), true);
			return false;
		}
		return true;
	}

	// The warning of the regions of ROWS with few pixels of the coarse data of E (mo.fewPixels), with those of the
	// computation that is running
	function noteFewPixels(rows, e, scale) {
		var text = mo.fewPixels(rows, e, scale);
		if (text) mo.withNotes(runNotes, function () { mo.noteWarning(text); });
	}

	// The warning of the change of the hour of MODIS or Landsat in a change between years of the LST or the clouds (mo.driftWarning) over PERIODS
	// (default: that of the panel), with those of the computation that is starting
	function noteDrift(e, periods) {
		var text = mo.driftWarning(e, periods || [state.period], state.seasonOn ? state.season : null, state.quality);
		if (text) mo.noteWarning(text, 'OrbitDrift');
	}

	// The warning that the region has land, which the NDCI counts (mo.landWarning): that of the entry of the panel, or of the
	// right axis OTHER, with METRIC. The fraction with water is a request of its own beside the computation ID, which does not wait for
	// it: the warning goes with the others, also if the result is already shown (noteLate)
	function noteLand(id, metric, other) {
		var of = null, e = entry();
		noteTide(id, metric, other);
		mo.withNotes(mo.noNotes(), function () {  // not about the result: those of its specs are already noted
			[null, other].forEach(function (x, k) {
				if (of || (k ? !x || x.custom : !e || e.custom)) return;
				var s = specOf(null, metric);
				if (k) s.ref = x.ref;
				if (mo.landCounts(s, metric)) of = {e: k ? x : e, s: s};
			});
		});
		if (!of) return;
		ee.Dictionary({water: ee.List([mo.waterShare(of.s, state.region.geometry())])}).evaluate(function (v, error) {
			if (id !== run) return;
			var water = error || !v ? undefined : v.water[0];
			if (water === null) return;  // no pixel with data
			var text = mo.landWarning(of.e, water);
			if (text) noteLate(text, 'LandInRegion');
		});
	}

	// The analyses whose results are compared between years or steps (services.tide_warning)
	var TIDAL = ['time_series', 'compare_series', 'anomalies', 'trend_table', 'trend_map', 'recovery_metrics', 'compare_map'];

	// The warning that part of the region is land that the tide covers (mo.tideWarning), of the entry of the panel or of the right axis
	// OTHER with METRIC, as that of noteLand: a request beside the computation ID. Not when its tide is taken out
	function noteTide(id, metric, other) {
		var e = entry(), kind = state.analysis;
		var steps = kind === 'area_by_class' && (state.areaKind === 'trend' || state.areaKind !== 'landcover' && state.areaStep !== 'none');
		if (TIDAL.indexOf(kind) < 0 && !steps || state.tide && (kind === 'time_series' && state.step === 'annual' ||
			kind === 'trend_table' && state.trendStep === 'annual')) return;
		if (!mo.tideCounts(e, metric) && !mo.tideCounts(other, metric)) return;
		ee.Dictionary({tidal: ee.List([mo.tidalShare(specOf(null, metric), state.region.geometry())])}).evaluate(function (v, error) {
			if (id !== run || error || !v) return;  // without the map, nothing is said
			var text = mo.tideWarning(v.tidal[0]);
			if (text) noteLate(text, 'Tide');
		});
	}

	// The warning that the mean or the median of the open-water NDWI over the region (that of the entry E, or of the right axis
	// OTHER), with METRIC in each step, is not the surface of its water (mo.openWaterWarning), with those of the computation that is starting
	function noteOpenWater(e, metric, other) {
		var text = mo.openWaterWarning(e, state.stat, metric) || mo.openWaterWarning(other, state.stat, metric);
		if (text) mo.noteWarning(text, 'OpenWaterMean');
	}

	function guarded(f) {
		return function again() {
			mo.resetNotes();  // a new computation: the warnings and data of its own specs
			try {
				f();
			} catch (e) {
				if (e.fill) return fillFirst(e, start(), again);
				if (e.openSea) return openSeaFirst(e.openSea, start(), again);
				message(e.message || String(e), true);
			}
		};
	}

	// Whether the region of ASKED is in the open sea (mo.openSea), which the variable of the computation ID needs (ready), then
	// AGAIN, which finds it in ASKED.valid. A whole sea is, as in services.open_sea; an error: not known, warned
	function openSeaFirst(asked, id, again) {
		var spec = state.regionSpec || {};
		if ((spec.sea || spec.sea_at) && !spec.within) {
			asked.valid.open_sea = true;
			return again();
		}
		mo.openSea(asked.region.geometry(100)).evaluate(function (v) {
			asked.valid.open_sea = Boolean(v);
			if (id === run) again();
		});
	}

	// quality landsat7 'fill': the steps that the ERROR of the core asks for (mo.filled) in the computation ID, then AGAIN,
	// which finds them
	function fillFirst(error, id, again) {
		message(t('filling'));
		mo.filled(error.fill.spec, error.fill.region, 1, error.fill.steps, state.info && {area: state.info.area, crs: state.info.crs},
			function (failed) {
				if (id !== run) return;
				if (failed) return fail(failed);
				again();
			});
	}

	// The title of a result of the entry E (or of what LABEL names: the variables of a profile by day of the year),
	// the region and its condition (where), EXTRA and the SEASON (by default that of the panel; null: none)
	function title(e, extra, label, season) {
		var where = whereText();
		if (season === undefined) season = state.seasonOn && e && !e.static ? state.season : null;  // that of the panel
		season = season ? [fmt(t('seasonTitle'), season[0], season[1])] : [];
		return [label || mo.entryName(e), state.regionName + (where ? ' (' + where + ')' : '')].concat(extra || [])
			.concat(season).join(' · ');
	}

	// The name of a file of the result NAME (its title) of the entry E, ending in SUFFIX: the data of Earth Engine by
	// the end of their ID, as services._file_stem
	function fileName(name, e, suffix) {
		suffix = suffix || '';
		if (e && e.custom && e.col) name = name.split(e.col).join(e.col.split('/').pop());
		return name.replace(/[^A-Za-z0-9_-]+/g, '_').slice(0, 90 - suffix.length) + suffix;
	}

	// Download of an image of the region as GeoTIFF (float, NoData -9999), with pixels as small as LIMITS allow (in a
	// large area, 1 to 10 km at least, as services._default_grid: mo.defaultScale); IMG
	// is the image, or a function of the pixel size that gives it (fixed layers: see mo.image). LABEL: that of the
	// button (default: Download GeoTIFF); SUFFIX: the end of the name of the file (the true colour: '_RGB', as
	// services.download_rgb)
	function downloadWidget(img, e, bands, name, label, suffix) {
		var panel = ui.Panel(), region = state.region, info = state.info;  // those of the result, not of a region chosen later
		suffix = suffix || '';
		panel.add(button(label || t('download'), function () {
			var native = Number(e.m), area = info.area;
			var res = mo.isLarge(area) ? mo.defaultScale(native, area, mo.TARGET_PIXELS) : native;
			var pixels = info.boundsArea / (res * res);
			var maxPixels = LIMITS.downloadBytes / (4 * bands.length);
			var scale = res * Math.max(1, Math.ceil(Math.sqrt(pixels / maxPixels)));
			panel.clear();
			panel.add(ui.Label(t('computing'), SMALL));
			ee.Image(typeof img === 'function' ? img(scale) : img).select(bands).toFloat().unmask(-9999, false).getDownloadURL({
				name: fileName(name, e, suffix),
				region: region.geometry().bounds(1000),
				scale: scale, crs: info.crs, format: 'GEO_TIFF', filePerBand: false
			}, function (url, error) {
				panel.clear();
				if (error) return panel.add(ui.Label(t('error') + error, {color: '#b00020'}));
				panel.add(row(ui.Label(fmt(t('downloadReady'), num(scale)), SMALL),
					ui.Label(t('downloadLink'), {fontSize: '12px'}, url)));
			});
		}));
		return panel;
	}

	// CSV of ROWS (their COLUMNS) as a download link of Earth Engine, named after NAME (of the entry E: see fileName)
	function csvWidget(rows, columns, name, e) {
		var panel = ui.Panel();
		panel.add(button(t('csv'), function () {
			panel.clear();
			panel.add(ui.Label(t('computing'), SMALL));
			ee.FeatureCollection(rows.map(function (r) {
				var p = {};
				columns.forEach(function (c) { p[c] = r[c] === null || r[c] === undefined ? '' : r[c]; });
				return ee.Feature(null, p);
			})).getDownloadURL('CSV', columns, fileName(name, e), function (url, error) {
				panel.clear();
				if (error) return panel.add(ui.Label(t('error') + error, {color: '#b00020'}));
				panel.add(ui.Label(t('csv') + ' ↓', {fontSize: '12px'}, url));
			});
		}));
		return panel;
	}

	// Pixel size of the percentiles of the colour ramp: about 250 000 pixels over the bounds of the region (1 to 10
	// km when they are of a large area: mo.defaultScale)
	function rangeScale(e) {
		return Math.max(Number(e.m), mo.defaultScale(e.m, state.info.boundsArea, 2.5e5));
	}

	// The colour range chosen by the user (Colour range, with the options of Map), for every map with a colour ramp:
	// {pcts: its percentiles (mo.checkPercentiles; a decimal comma too), vmin, vmax: the ends given (null: from its
	// percentile)}; its errors before Earth Engine
	function colourRange() {
		var pcts = mo.checkPercentiles([state.pctLo, state.pctHi].map(function (x) {
			return String(x === null || x === undefined ? '' : x).trim().replace(',', '.');
		}));
		var ends = mo.checkRange(state.rangeMin, state.rangeMax);
		return {pcts: pcts, vmin: ends[0], vmax: ends[1]};
	}

	// The percentiles of the true colour with the colour range CR: those of the user if they changed them (also to 1
	// and 99), those of the true colour (maps.RGB_STRETCH, 2 and 98) otherwise; it takes no minimum nor maximum
	function rgbPcts(cr) {
		return state.pctSet ? cr.pcts.slice() : mo.RGB_STRETCH.slice();
	}

	function isNumber(x) {
		return typeof x === 'number' && isFinite(x);
	}

	// Whether the evaluated percentiles ST of a map ({value_lo, value_hi}) are numbers (null: a map without pixels)
	function hasRange(st) {
		return Boolean(st) && isNumber(st.value_lo) && isNumber(st.value_hi);
	}

	// A percentile as the legend writes it (1, 2.5; 2,5 in Spanish)
	function pctNum(p) {
		var x = String(Number(p));
		return state.lang === 'es' ? x.replace('.', ',') : x;
	}

	// How the colour ramp of a map was stretched, in words (maps.stretch_text), from STRETCH (mo.stretchOf; symmetric:
	// around 0, as the difference and the slope; log: on a logarithmic scale, mo.isLog) over OVER (a key st_of_*: 'map', 'difference', 'frames'...)
	function stretchText(stretch, over) {
		var text = rangeText(stretch, over);
		return text && stretch.log ? text + ' ' + t('st_log') : text;
	}

	// stretchText without its scale
	function rangeText(stretch, over) {
		if (!stretch) return '';
		if (stretch.method === 'given') return t('st_given');
		if (stretch.method === 'catalog') return t(over === 'rgb' ? 'st_rgbCatalog' : 'st_catalog');
		if (stretch.method === 'fixed') return t('st_fixed');
		if (over === 'union') {  // the frames of an animation with the same colours (mo.frameUnion)
			var q = stretch.percentiles.map(pctNum);
			if (stretch.method === 'mixed') {
				return stretch.given === 'min' ? fmt(t('st_unionMinGiven'), q[1]) : fmt(t('st_unionMaxGiven'), q[0]);
			}
			return fmt(t('st_union'), q[0], q[1]);
		}
		var p = stretch.percentiles.map(pctNum), of = t('st_of_' + (over || 'map'));
		if (stretch.method === 'mixed' && stretch.symmetric) {  // the other end, symmetric around 0
			return fmt(t(stretch.given === 'min' ? 'st_minGivenSym' : 'st_maxGivenSym'), p[0], p[1], of);
		}
		if (stretch.method === 'mixed') {
			return stretch.given === 'min' ? fmt(t('st_minGiven'), p[1], of) : fmt(t('st_maxGiven'), p[0], of);
		}
		return fmt(t(stretch.symmetric ? 'st_symmetric' : 'st_percentiles'), p[0], p[1], of);
	}

	// The boxes of the colour range: the two percentiles, and the minimum and maximum (optional)
	function colourRangeWidgets() {
		function textbox(key, width, hint) {
			return ui.Textbox({placeholder: hint || '', value: state[key], style: {width: width},
				onChange: function (v) {
					state[key] = v;
					if (key === 'pctLo' || key === 'pctHi') state.pctSet = true;
				}});
		}
		return [row(ui.Label(t('colourRange')), textbox('pctLo', '45px'), ui.Label('–'), textbox('pctHi', '45px')),
			row(ui.Label(t('rangeMin')), textbox('rangeMin', '70px', t('rangeOptional')), ui.Label(t('rangeMax')),
				textbox('rangeMax', '70px', t('rangeOptional'))),
			ui.Label(t('colourRangeNote'), SMALL)];
	}

	// Map -----------------------------------------------------------------------------------------------------------

	// Why the map of the variable cannot have the true colour of its images (a key of T), or null if it can: a fixed
	// layer, a variable whose images have no red, green and blue bands (mo.rgbOf), a comparison of two periods (the map
	// is their difference) and the metrics that give no colours (sum, std, count, mode: mo.checkRgbMetric)
	function noRgbReason() {
		var e = entry();
		if (e.static) return 'rgbStatic';
		if (!mo.rgbOf(e)) return 'rgbNone';
		if (state.compareOn) return 'rgbCompare';
		try {
			mo.checkRgbMetric(state.mapMetric);
			if (state.temporal !== 'period') mo.checkRgbMetric(state.interannual);
		} catch (err) {
			return 'rgbMetric';
		}
		return null;
	}

	// The layer of the map chosen: 'index', 'rgb' (the true colour of its images) or 'both' (the true colour, and the
	// index on top of it); the index when there is no true colour (noRgbReason)
	function mapLayer() {
		return noRgbReason() ? 'index' : state.mapLayer;
	}

	function addMap() {
		addMapWith(null);
	}

	// the map, with the threshold FDR of its p-values (the z with the false discovery rate: computed first)
	function addMapWith(fdr) {
		var e = entry();
		computed(state.compareOn && !e.static ? 'compare_map' : mapLayer() === 'rgb' ? 'rgb_map' : 'map_layer');
		if (!ready(e)) return;
		var s = specOf(null, state.mapMetric);
		s.temporal = state.temporal;
		s.interannual = state.interannual;
		var geom = state.region.geometry();
		var layer = mapLayer();
		var img, name;
		if (e.static) {  // a fixed layer without dates (elevation, slope): no metric, period nor comparison
			var region = state.region;
			img = function (scale) { return mo.image(s, geom, scale).clipToCollection(region); };
			name = title(e);
			if (mo.isCategorical(e)) return addClassMap(e, img, name);  // class codes: a colour per class
		} else if (state.compareOn) {
			var o = specOf(state.other, state.mapMetric);
			noteDrift(e, [state.period, state.other]);
			o.temporal = s.temporal;
			o.interannual = s.interannual;
			mo.checkDates(s, 'comparisons of periods');
			s = mo.wholePeriod(s, state.zOn ? 'annual' : s.temporal);  // without the incomplete totals
			o = mo.wholePeriod(o, state.zOn ? 'annual' : o.temporal);
			if (state.zOn) {  // the standardized anomaly: the years of each period (services._z_comparison)
				img = mo.zComparisonImage(s, o, geom, state.zDetrend).clipToCollection(state.region);
				name = title(e, [metricName(state.mapMetric), 'z ' + o.period.join('/') + ' / ' + s.period.join('/') +
					(state.zDetrend ? ' ' + t('zDetrended') : '')]);
			} else {
				img = mo.comparisonImage(s, o, geom).clipToCollection(state.region);
				name = title(e, [metricName(state.mapMetric), o.period.join('/') + ' − ' + s.period.join('/')]);
			}
		} else {
			img = mo.image(s, geom).clipToCollection(state.region);
			name = title(e, [metricName(state.mapMetric), s.period.join('/')]);
		}
		// the z with the false discovery rate of Benjamini-Hochberg (services.compare_map with fdr): its threshold p*
		// first, from the p-values of every pixel of the data or, in a bigger region, of those under FDR_POINTS points
		var fdrQ = state.compareOn && !e.static && state.zOn && state.zFdr ? mo.checkFdr(state.zFdr) : null;
		if (fdrQ && !fdr) {
			var fdrScale = Number(e.m), fdrSample = rangeScale(e) > fdrScale ? mo.FDR_POINTS : null;
			colourRange();  // its errors before Earth Engine
			var fdrId = start();
			mo.comparedGaps([s, o], geom, 'annual', function (error, left) {  // the years left out, for z*
				if (fdrId !== run) return;
				if (error) return message(error.message, true);
				mo.fdrHistogram(img, geom, fdrScale, fdrSample).evaluate(guardedAsync(fdrId, function (h) {
					var info = mo.zStar(mo.bhThreshold(mo.fdrCounts(h), fdrQ), s, o.period, state.zDetrend, left);
					info.scale = fdrScale;
					if (fdrSample) info.sampled = true;
					mo.resetNotes();  // those of the specs of the map, made again
					addMapWith(info);
				}));
			}, zYears());
			return;
		}
		if (fdrQ) {
			img = mo.fdrApply(img, fdr);
			name = name + ' · ' + mo.fdrNote(fdr, state.lang);
			if (fdr.m && !fdr.p_star) {  // no significant pixel: no colours to compute
				var emptyId = start();
				return mo.comparedGaps([s, o], geom, 'annual', function () {  // its warnings
					if (emptyId !== run) return;
					emptyLegend(name);
					show([ui.Label(name, {fontWeight: 'bold'}), ui.Label('⚠ ' + mo.nothingText(fdr, state.lang,
						'difference'), WARNING)]);
				});
			}
		}
		// the true colour of the same images and pixels, with the same metric (services.rgb_map)
		var rgb = layer === 'index' ? null : mo.image(s, geom, null, true).clipToCollection(state.region);
		var rgbName = name + ' · ' + t('l_rgb');
		var cr = colourRange();  // its errors before Earth Engine
		var given = [cr.vmin !== null, cr.vmax !== null];
		var id = start();
		if (state.compareOn && !e.static) noteLand(id, state.mapMetric);
		var compare = state.compareOn && !e.static;
		var zMap = compare && state.zOn;
		var band = e.static ? img() : compare ? img.select(zMap ? 'z' : 'difference') : img;
		var scale = rangeScale(e);
		// the entry for the colour ramp: the range of a spread (standard deviation, coefficient of variation) is not
		// that of the variable (services.ramp_entry)
		var ramped = e.static ? e : mo.rampEntry(e, state.mapMetric, state.temporal, state.interannual);
		// the range of each layer in a request of its own (one that fails does not take the other with it), drawn when
		// both have come
		var st = {}, failed = {}, pending = 0;
		function got(what) {
			return function (value, error) {
				st[what] = value;
				failed[what] = Boolean(error);
				if (--pending === 0) draw();
			};
		}
		// the percentiles of the colour range (maps.STRETCH by default) of the index, unless both ends are given, and
		// those of the true colour
		var indexRange = layer !== 'rgb' && !(given[0] && given[1]);
		if (layer !== 'rgb') pending++;  // also with both ends given: the pixels without data
		if (rgb) pending++;
		// the years or months with a gap in a map of their mean, only a warning (services._build)
		if (!compare && !e.static && s.temporal && s.temporal !== 'period') {
			mo.gapsOf(s, geom, mo.seriesBins(s, s.temporal), 'map', function () {
				if (id === run) ask();
			});
		} else if (!compare) ask();
		else {  // first, the years with a gap of the collection, for their warnings (services._compared_gaps)
			mo.comparedGaps([s, o], geom, zMap ? 'annual' : s.temporal, function (error) {
				if (id !== run) return;
				if (error) return message(error.message, true);
				ask();
			}, zMap ? zYears() : null);
		}

		function ask() {
			if (layer !== 'rgb') {
				mo.percentiles(band, geom, scale, indexRange ? cr.pcts : null, true, mo.whereMask(s, geom, scale))
					.evaluate(got('index'));
			}
			if (rgb) mo.rgbPercentiles(rgb, geom, scale, rgbPcts(cr)).evaluate(got('rgb'));
		}

		function draw() {
			if (id !== run) return;
			try {
				drawLayers();
			} catch (err) {  // e.g. an end of the colour range beyond the other (mo.ordered)
				message(err.message || String(err), true);
			}
		}

		function drawLayers() {
			var widgets = [];
			var rvis = rgb ? mo.rgbVis(failed.rgb ? null : st.rgb) : null;  // 0 to 0.3 if they cannot be computed
			var rgbFixed = rgb && (failed.rgb || !mo.RGB_BANDS.every(function (b) {
				return st.rgb && isNumber(st.rgb[b + '_lo']) && isNumber(st.rgb[b + '_hi']);
			}));
			if (rgb) map.addLayer(rgb, rvis, rgbName);  // first, under the index (Both)
			if (layer !== 'rgb') {
				var stats = indexRange && !failed.index && hasRange(st.index) ? st.index : null;
				var catalog = indexRange && !stats;  // the range of the catalog (0 to 1 for the data outside it)
				var stretch = mo.stretchOf(cr.pcts, given[0], given[1], catalog);
				var vis;
				if (compare && given[0] && given[1]) {
					vis = {min: cr.vmin, max: cr.vmax, palette: mo.diverging(e)};
				} else if (compare && catalog) {
					var span = typeof ramped.minp === 'number' && typeof ramped.maxp === 'number' ?
						(ramped.maxp - ramped.minp) / 4 : 0.1;
					vis = {min: given[0] ? cr.vmin : -span, max: given[1] ? cr.vmax : span, palette: mo.diverging(e)};
				} else if (compare) {  // symmetric around 0 (services.compare_map), then the end given
					var auto = mo.visParams(stats, null);
					vis = mo.trendVis('difference', auto.min, auto.max, mo.diverging(e));
					if (given[0]) vis.min = cr.vmin;
					if (given[1]) vis.max = cr.vmax;
					var ends = mo.ordered(vis.min, vis.max, given[0], given[1], zMap ? 'the z' : 'the difference');
					vis.min = ends[0];
					vis.max = ends[1];
					stretch.symmetric = stretch.method === 'percentiles' || stretch.method === 'mixed';
				} else {
					vis = mo.visParams(stats, ramped, null, cr.vmin, cr.vmax);
					stretch.log = mo.isLog(ramped, vis.min, vis.max);
				}
				map.addLayer(band, vis, name);
				var unit = zMap ? t('zUnit') : unitText(e, state.mapMetric, state.temporal === 'period' ? null :
					state.interannual);
				colourBar(vis, name + (unit ? ' ' + unit : ''), stretchText(stretch, zMap ? 'z' : compare ? 'difference' :
					'map'), stretch.log);
				// the pixels that the map does not paint, unless only the significant ones are (services.compare_map)
				var empty = compare && zMap && fdrQ ? '' : mo.noDataText(mo.noData(s, failed.index ? null : st.index,
					zMap ? 'z' : compare ? 'periods' : null), state.lang);
				if (empty) legend.add(ui.Label(empty, {fontSize: '11px', color: '#555', margin: '2px 0 0 0', maxWidth: '220px'}));
				widgets.push(ui.Label(name, {fontWeight: 'bold'}));
				if (catalog) widgets.push(ui.Label(t(e.custom ? 'rangeNoteData' : 'rangeNote'), SMALL));
				widgets.push(downloadWidget(img, e, zMap ? mo.Z_BANDS : compare ? ['difference', 'reference', 'other'] :
					['value'], name));
				if (compare && !zMap) {
					widgets.push(button(t('swipe'), function () { swipePeriods(img, e, ramped, s, o, cr); }));
				}
			}
			if (rgb) {
				rgbLegend(rvis, rgbName, layer === 'both',
					stretchText(rgbFixed ? {method: 'catalog'} : mo.stretchOf(rgbPcts(cr)), 'rgb'));
				widgets.push(ui.Label(rgbName, {fontWeight: 'bold'}));
				widgets.push(ui.Label(rgbCaption(rvis), SMALL));
				if (failed.rgb) widgets.push(ui.Label(t('rgbRangeNote'), SMALL));
				widgets.push(downloadWidget(rgb, e, mo.RGB_BANDS, name, t('downloadRgb'), '_RGB'));
			}
			show(widgets);
		}
	}

	// The map of a categorical layer E (ECOREGION, BIOME; services.map_layer): the colour of each class, the legend of
	// the classes in the region (at most CLASSES_SHOWN, then how many more) and its GeoTIFF (IMG: a function of the pixel
	// size; the majority class on pixels more than twice as big as those of the data)
	var CLASSES_SHOWN = 25;

	function addClassMap(e, img, name) {
		var id = start();
		mo.classesIn(e, state.region.geometry()).evaluate(guardedAsync(id, function (ids) {
			var codes = mo.presentCodes(e, ids);
			map.addLayer(img(), mo.classVis(e, codes), name);
			var shown = mo.categoryLegend(e, codes, state.lang), cut = shown.slice(0, CLASSES_SHOWN);
			var more = shown.length > cut.length ? [fmt(t('moreClasses'), shown.length - cut.length)] : [];
			classLegend(name, cut.map(function (c) { return c.label; }).concat(more),
				cut.map(function (c) { return c.color.slice(1); }).concat(more.length ? ['ffffff'] : []));
			show([ui.Label(name, {fontWeight: 'bold'}), ui.Label(fmt(t('classesShown'), shown.length), SMALL),
				downloadWidget(img, e, ['value'], name)]);
		}));
	}

	// The swipe of a comparison (as the split maps of geemap): the reference period on the left and the other one on the
	// right, in two maps that move together, with the same colours (from the percentiles of the colour range of both,
	// those of a period without pixels left out; the range of the catalog if neither has them; the ends given) and their colour bar on the left map. The
	// legend of the map of the app (that of the difference) stays as it is; any other result, Close or Back to one map
	// show that map again (oneMap)
	function swipePeriods(img, e, ramped, s, o, cr) {
		cr = cr || colourRange();  // that of the map of the comparison
		var geom = state.region.geometry();
		var both = img.select('reference').addBands(img.select('other'));
		var id = start();
		both.reduceRegion({reducer: mo.stretchReducer(cr.pcts), geometry: geom, scale: rangeScale(e), bestEffort: true,
			maxPixels: 1e6, tileScale: 4}).evaluate(guardedAsync(id, function (st) {
			function numbers(values) {  // null for a period without pixels (Math.min would take it as 0)
				return values.filter(isNumber);
			}
			st = st || {};
			var los = numbers([st.reference_lo, st.other_lo]), his = numbers([st.reference_hi, st.other_hi]);
			var computed = los.length > 0 && his.length > 0;
			var vis = mo.visParams(computed ? {value_lo: Math.min.apply(null, los), value_hi: Math.max.apply(null, his)} :
				null, ramped, null, cr.vmin, cr.vmax);
			var stretch = mo.stretchOf(cr.pcts, cr.vmin !== null, cr.vmax !== null, !computed);
			stretch.log = mo.isLog(ramped, vis.min, vis.max);
			var left = ui.Map(), right = ui.Map();
			[left, right].forEach(function (m) { m.setOptions('HYBRID'); m.setControlVisibility({layerList: false}); });
			left.addLayer(img.select('reference'), vis, s.period.join('/'));
			right.addLayer(img.select('other'), vis, o.period.join('/'));
			var key = ui.Panel({style: {position: 'bottom-left', padding: '6px 8px'}});
			var unit = unitText(e, s.metric, s.temporal === 'period' ? null : s.interannual);
			addColourBar(vis, title(e, [metricName(s.metric)]) + (unit ? ' ' + unit : ''), null, key,
				stretchText(stretch, 'periods'), stretch.log);
			left.add(key);
			var leftNav = navPanel();  // in a narrow window, the way back to the panel and the results
			left.add(leftNav);
			ui.Map.Linker([left, right]);
			left.centerObject(geom);
			var split = ui.SplitPanel({firstPanel: left, secondPanel: right, wipe: true, style: {stretch: 'both'}});
			show([ui.Label(t('swipe'), {fontWeight: 'bold'}),
				ui.Label(fmt(t('swipeNote'), s.period.join('/'), o.period.join('/')), SMALL),
				button(t('oneMap'), function () {
					oneMap();
					openResults(false);
				})]);
			ui.root.widgets().set(1, split);  // after show, which puts the map of the app back
			swiped = true;
			mainMap = split;
			mapNavs = [mapNav, leftNav];
			layout();
		}));
	}

	function mapWidgets() {
		var w = [];
		var between = METRICS.map(function (m) { return {value: m, label: metricName(m)}; });  // interannual, without the sum
		w.push(row(ui.Label(t('metric')), metricSelect(state.mapMetric, function (v) {
			state.mapMetric = v;
			render();  // the true colour takes only some metrics (the Layer)
		})));
		var temporal = mo.TEMPORAL.map(function (x) { return {value: x, label: t('t_' + x)}; });
		var time = [row(ui.Label(t('temporal')), select(temporal, state.temporal, function (v) {
			state.temporal = v;
			render();
		}, '190px'))];
		if (state.temporal !== 'period') {
			time.push(row(ui.Label(t('interannual')), select(between, state.interannual, function (v) {
				state.interannual = v;
				render();
			})));
		}
		w = w.concat(entry().static ? disable(time) : time);  // a fixed layer: no aggregation in time
		// the index, the true colour of its images or both; greyed out, with the reason, when there is no true colour
		var why = noRgbReason();
		var layers = ['index', 'rgb', 'both'].map(function (x) { return {value: x, label: t('l_' + x)}; });
		var layer = select(layers, mapLayer(), function (v) {
			state.mapLayer = v;
			render();
		}, '190px');
		layer.setDisabled(Boolean(why));
		w.push(row(ui.Label(t('layer')), layer));
		if (why) w.push(ui.Label(t(why), SMALL));
		else if (state.mapLayer !== 'index') w.push(ui.Label(t('rgbNote'), SMALL));
		w = w.concat(colourRangeWidgets());
		w.push(button(t('addMap'), guarded(addMap)));
		return w;
	}

	// Area by class (services.area_by_class) ------------------------------------------------------------------------

	// Hectares and % of each class over each feature of the region, of a land cover map of a year, of the variable cut
	// at the breaks (its map, as Map) or of its trend on each pixel (as Trends): a bar chart, a table and the CSV
	function areaByClass() {
		var kind = state.areaKind, regions = state.region, img, legend, extra = {}, name, native, colours, before;
		var trendFdr = null, trendN = null, chance = null;  // of the trend: its threshold, its years and what chance would give
		computed('area_by_class');
		if (regionWaits()) return;
		if (!state.region || !state.info) return message(t('noRegion'), true);
		var geom = regions.geometry();
		if (kind === 'landcover' && state.areaChangeOn) return landcoverChanges();
		if (kind === 'landcover') {
			// as services.area_by_class: the land cover mask and where are for the classes of a variable
			if (state.landcoverOn || state.whereOn) return message(t('areaNoWhere'), true);
			var m = mo.landcoverMap(state.areaMap);
			var year = state.areaYear || mo.landcoverDefaultYear(m);
			img = mo.landcoverSource(m, year, geom).rename('class');
			legend = Object.keys(m.classes).map(Number).sort(function (a, b) { return a - b; }).map(function (code) {
				return [code, code + ' ' + m.names[String(code)], {landcover: m.classes[String(code)]}];
			});
			colours = legend.map(function (c) { return mo.LANDCOVER_COLOURS[c[2].landcover] || '9e9e9e'; });
			extra = {map: m.name, year: year};
			name = fmt(t('areaOf'), m.name + ' ' + year);
			native = Number(m.m);
		} else {
			var e = entry();
			if (!ready(e)) return;
			native = Number(e.m);
			if (kind === 'classes') {  // its own classes, on its pixels of the data (the legend: those with area)
				if (!mo.isCategorical(e)) return message(t('notCategorical'), true);
				img = mo.image(specOf(null, state.mapMetric), geom).rename('class');
				legend = null;
				name = fmt(t('areaOf'), title(e));
			} else if (kind === 'breaks') {
				if (mo.isCategorical(e)) {  // classes.mode_of: a categorical layer has its own classes
					return message('the classes of ' + e.index + ' (' + e.sensor + ') are its own (a categorical layer, ' +
						'of class codes): give no breaks', true);
				}
				if (state.areaStep !== 'none' && !e.static) return areasByStep(e);
				var cuts = mo.checkBreaks(state.areaBreaks);
				var s = specOf(null, state.mapMetric);
				s.temporal = state.temporal;
				s.interannual = state.interannual;
				var unit = unitText(e, state.mapMetric, state.temporal === 'period' ? null : state.interannual)
					.replace(/^\[|\]$/g, '');
				img = mo.classifyBreaks(mo.image(s, geom), cuts);
				legend = mo.breakClasses(cuts, unit === 'unitless' ? '' : unit, state.lang).map(function (c) {
					return [c[0], c[1], {value_from: c[2], value_to: c[3]}];
				});
				colours = mo.breakColours(cuts, mo.rampEntry(e, state.mapMetric, state.temporal, state.interannual));
				name = title(e, [metricName(state.mapMetric)].concat(e.static ? [] : [s.period.join('/')]));
			} else {
				var ts = specOf(null, state.trendMetric);
				noteDrift(e);
				var part = state.trendStep === 'annual' ? 0 : state.trendPart;
				trendYears(ts, state.trendStep, part);  // its errors before Earth Engine
				var q = mo.checkFdr(state.fdr);  // before Earth Engine
				var trendOf = function (least) {
					return mo.trendImage(ts, geom, state.trendStep, part, state.trendMetric, least, state.trendTest);
				};
				img = mo.classifyTrend(trendOf(2), 0.05);  // its errors and warnings
				before = function (id, then) {
					trendNotes(ts, state.trendStep, part, false, false, id, function (least, years) {
						var trend = mo.withNotes(mo.noNotes(), function () { return trendOf(least); });
						trendN = years;
						if (!q) {
							img = mo.classifyTrend(trend, 0.05);
							return then();
						}
						// the threshold of the map of the trend (trendMap): every pixel of the data, or those under random points
						var sample = rangeScale(e) > native ? mo.FDR_POINTS : null;
						threshold(native, sample, function (info) {
							// no centre of a big pixel in a small region: on finer ones (services._class_image)
							if (!info.m && pixel !== scale) threshold(pixel, null, classed);
							else classed(info);
						});
						function threshold(size, points, done) {
							mo.fdrHistogram(trend, geom, size, points).evaluate(guardedAsync(id, function (h) {
								done(mo.bhThreshold(mo.fdrCounts(h), q));
							}));
						}
						function classed(info) {
							trendFdr = info;
							img = mo.classifyTrend(trend, null, info);
							then();
						}
					});
				};
				legend = mo.TREND_CLASSES.map(function (c) { return [c[0], state.lang === 'es' ? c[3] : c[1], {}]; });
				colours = mo.trendClasses(e).map(function (c) { return c[2]; });
				name = title(e, [t('trendMap'), ts.period.join('/')].concat(testName(true), q ? ['FDR q = ' + q] : []));  // not from the months
			}
		}
		var scale = mo.areaScale(native, state.info.area);
		// the climate: on finer pixels, as regionStats (mo.finePixel)
		var pixel = kind === 'landcover' ? scale : mo.reductionPixel(entry(), scale, state.info.area);
		var id = start();
		if (kind !== 'landcover') noteLand(id, kind === 'trend' ? state.trendMetric : state.mapMetric);
		var covered = kind === 'breaks' || kind === 'trend';  // also the area without data (services.area_by_class)
		var where = covered ? mo.whereMask(specOf(null, state.mapMetric), geom, scale) : null;
		if (before) before(id, hectares);  // the warnings of the trend, and the years that its pixels need
		else hectares();
		function hectares() {
		if (covered) img = mo.withNoData(img, where);
		mo.classHectares(img, regions, pixel, state.info.crs).evaluate(guardedAsync(id, function (fc) {
			if (kind === 'classes') {  // the classes with area, with their colours (services.area_by_class)
				legend = mo.classAreaLegend(entry(), fc.features, state.lang);
				colours = legend.map(function (c) { return mo.categoryColour(entry(), c[0]); });
			}
			if (covered) mo.withNotes(runNotes, function () { mo.lowCoverage(mo.splitNoData(fc.features)); });
			var rows = mo.areaRows(fc.features, legend, extra);
			if (kind !== 'landcover') {  // the area with data of each feature, in pixels
				noteFewPixels(fc.features.map(function (f) {
					return {region: String(f.properties.name), n_pixels: (f.properties.groups || []).reduce(function (a, g) {
						return a + g.sum;
					}, 0) * 1e4 / (scale * scale)};
				}), e, scale);
			}
			if (kind === 'trend') {
				chance = mo.byChance(rows, 0.05, state.trendTest, trendN, trendFdr);
				if (!trendFdr) rows = mo.addChance(rows, chance ? chance.share : 0.05);
			}
			var expected = kind === 'trend' && !trendFdr;  // the column of the hectares expected by chance
			var regionNames = regionsOf(rows);
			var shown = rows.filter(function (r) { return r.ha > 0; });
			var colour = {};
			legend.forEach(function (c, i) { colour[c[1]] = '#' + colours[i]; });
			var table = [[t('areaClass'), t('hectares'), {role: 'style'}]].concat(shown.map(function (r) {
				return [(regionNames.length > 1 ? r.region + ': ' : '') + r.label, r.ha, barStyle(colour[r.label])];
			}));
			var longest = shown.reduce(function (a, r, i) { return Math.max(a, String(table[i + 1][0]).length); }, 0);
			var group = kind === 'classes' ? mo.categoryGroupEntry(entry()) : null;  // the biome of each ecoregion
			var cols = ['region', 'class', 'label'].concat(kind === 'landcover' ? ['landcover'] :
				kind === 'breaks' ? ['value_from', 'value_to'] : group ? ['group', 'group_label'] : [])
				.concat(['ha', 'percent'], covered ? ['coverage'] : [], expected ? ['by_chance_ha'] : []);
			show([ui.Label(name, {fontWeight: 'bold'}),
				ui.Chart(table, 'BarChart', barRows(shown.length, longest, {legend: {position: 'none'},
					hAxis: {title: t('hectares'), viewWindow: {min: 0}}})),
				ui.Chart([[t('areaClass'), t('hectares'), t('areaPercent')].concat(expected ? [t('byChanceHa')] : [])].concat(
					shown.map(function (r) {
						return [(regionNames.length > 1 ? r.region + ': ' : '') + r.label, num(r.ha, 4),
							r.percent === null ? '' : num(r.percent, 3)].concat(expected ? [num(r.by_chance_ha, 4)] : []);
					})), 'Table')].concat(chance ? [ui.Label(mo.chanceText(chance, state.lang), SMALL)] : [], [
				ui.Label(fmt(t('areaNote'), num(scale)) + (kind === 'trend' ? ' ' + t('areaTrendNote') : ''), SMALL),
				csvWidget(rows, cols, name, kind === 'landcover' ? null : entry())], group ? [
				ui.Chart([[t('areaClass'), t('hectares'), t('areaPercent')]].concat(
					mo.classGroupRows(fc.features, legend, group, state.lang).map(function (r) {
						return [(regionNames.length > 1 ? r.region + ': ' : '') + r.label, num(r.ha, 4),
							r.percent === null ? '' : num(r.percent, 3)];
					})), 'Table')] : []));
		}));
		}
	}

	// The style of a bar of the colour COLOUR, with an edge: the lightest class of a ramp (e.g. the highest elevations) is white
	function barStyle(colour) {
		return (colour ? 'color: ' + colour + '; ' : '') + 'stroke-color: #555555; stroke-width: 0.5';
	}

	// The OPTIONS of a chart of horizontal bars with a height for its N rows: with the usual one, the bars of many classes and
	// regions (from about 80) are too thin to be seen, or are not drawn, and most of them lose their name.
	// Google Charts folds the names that do not fit and then leaves out every other one: room for them (LONGEST, the characters of
	// the longest, about 6 px each) at the left, up to 190 px, and for their lines beyond it
	function barRows(n, longest, options) {
		if (n <= 4) return options;
		var left = Math.min(190, 6 * longest + 15), lines = Math.min(3, Math.ceil(6 * longest / 170));
		options.height = Math.max(200, (lines > 1 ? 15 * lines : 16) * n + 60);
		options.chartArea = {top: 10, bottom: 45, left: left, right: 15};
		options.vAxis = {textStyle: {fontSize: 11}};
		return options;
	}

	// The variable cut at the breaks in each step of the period (services.area_by_class with breaks and a step): the hectares of
	// each class through time (a chart per class, with its own axis from 0), their key figures, a table and the CSV
	var AREA_NAMED = 6;  // the steps that a line of the empty ones names (classes.MAX_NAMED)
	var AREA_CHARTS = 8;  // the classes with a chart, the first ones (charts.area_steps_png)
	function areasByStep(e) {
		var step = state.areaStep, metric = state.mapMetric, regions = state.region, geom = regions.geometry();
		mo.checkDates(specOf(null, metric), 'area by class in steps');
		var cuts = mo.checkBreaks(state.areaBreaks), s = mo.withMetric(specOf(null, metric), metric);
		noteDrift(e);
		var steps = mo.seriesBins(s, step), unit = unitText(e, metric, null).replace(/^\[|\]$/g, '');
		var legend = mo.breakClasses(cuts, unit === 'unitless' ? '' : unit, state.lang).map(function (c) {
			return [c[0], c[1], {value_from: c[2], value_to: c[3]}];
		});
		var colours = mo.breakColours(cuts, mo.rampEntry(e, metric));
		var scale = mo.areaScale(Number(e.m), state.info.area), pixel = mo.reductionPixel(e, scale, state.info.area);
		var images = mo.classImages(s, geom, steps, cuts, mo.whereMask(s, geom, scale));
		var left = mo.partialSums(s, steps, metric, false, null, step);  // the totals with a part of their days
		var name = title(e, [metricName(metric) + ' · ' + t('ac_' + step).toLowerCase(), s.period.join('/')]);
		var id = start();
		noteLand(id, metric);
		mo.regionCounts(s, regions, steps, guardedAsync(id, function (n) {
			mo.classSteps(images, legend.map(function (c) { return c[0]; }), regions, pixel, state.info.crs, function (error, byStep) {
				if (id !== run) return;
				if (error) return fail(error);
				var rows = mo.stepAreaRows(steps, byStep, legend, n);
				// the filter of the lowest step, for the warning of markAreas
				mo.withLowest(s, metric, mo.areaSeries(rows, legend.length), steps, {}, regions, scale, state.info.crs, state.info.area,
					guardedAsync(id, function () { shown(rows); }));
			}, function (k, all) { if (id === run) message(fmt(t('progress'), k, all)); });
		}));
		function shown(rows) {
			var series;
			mo.withNotes(runNotes, function () { series = mo.markAreas(s, rows, legend.length, steps, step, left); });
			noteFewPixels(series.map(function (r) {
				return {region: r.region, date: r.date, n_pixels: (r.value || 0) * 1e4 / (scale * scale)};
			}), e, scale);
			if (!rows.some(function (r) { return r.ha !== null; })) return noData();
			var names = regionsOf(rows), one = names.length === 1, season = mo.seasonOf(step, s.season);
			var has = function (k) { return rows.some(function (r) { return r[k] && (k === 'partial' || !r.partial); }); };
			var named = function (r) { return (one ? '' : r.region + ': ') + r.label; };
			var charts = legend.slice(0, AREA_CHARTS).map(function (c, i) {
				return areaStepChart(rows.filter(function (r) { return r['class'] === c[0]; }), names, c[1], '#' + colours[i], season, step === 'annual');
			});
			var keys = mo.areaSummary(rows, step, s.season).map(function (k) {
				if (!k.first) return ui.Label(fmt(t('areaKeyNone'), named(k)));
				var of = function (r) { return num(r.ha, 4) + ' ha (' + r.name + ')'; };
				var by = function (c, key) {
					if (!k.changes || !k.changes[c].ha) return '';
					var ch = k.changes[c], sign = ch.ha > 0 ? '+' : '';  // always both; from 0 ha there is no %
					return ' [' + fmt(t(key), sign + num(ch.ha, 4) + ' ha' +
						(ch.percent === null ? '' : ' (' + sign + num(ch.percent, 3) + ' %)')) +
						(ch.unsure ? '; ' + t('areaUnsure') : '') + ']';
				};
				var pOf = function (p) { return p < 0.001 ? 'p < ' + num(0.001) : 'p = ' + num(p, p > 0.045 && p < 0.055 ? 4 : 2); };
				var T = k.trend, trend = !T ? '' : '; ' + fmt(t('areaTrend'), (T.slope > 0 ? '+' : '') + num(T.slope, 3),
					t(T.significant ? 'areaTrendYes' : 'areaTrendNo'), pOf(T.p_value), T.first_year, T.last_year, T.n) +
					(T.significant && !T.slope && T.tau ? t(T.tau > 0 ? 'areaTrendUp' : 'areaTrendDown') : '') +
					(T.significant && T.p_ar1 >= 0.05 ? fmt(t('areaTrendAr1'), pOf(T.p_ar1)) : '') + (T.unsure ? t('areaTrendUnsure') : '');
				return ui.Label(fmt(t('areaKey'), named(k), of(k.first), of(k.lowest) + by('first_lowest', 'areaFrom1'), of(k.highest),
					of(k.last) + by('first_last', 'areaFrom1') + by('lowest_last', 'areaFromLow')) + trend);
			});
			var empty = mo.emptySteps(rows, steps, step, s).map(function (g) {  // why some rows are empty
				var more = g.names.length - AREA_NAMED;
				return ui.Label(fmt(t(!g.none ? 'areaEmptyPixels' : s.season && s.season.length ? 'areaEmptySeason' : 'areaEmpty'),
					(g.regions ? g.regions.join(', ') + ', ' : '') + g.names.slice(0, AREA_NAMED).join(', ') +
					(more > 0 ? fmt(t('areaEmptyMore'), more) : '')) + (g.none && g.scene ? t('areaEmptyScene') : '') + (g.fill ? t('areaEmptyFill') : ''), SMALL);
			});
			var cols = ['region', 'date', 'class', 'label', 'value_from', 'value_to', 'ha', 'percent', 'coverage', 'no_data_ha',
				'n_images'].concat(['partial', 'low_coverage'].filter(function (k) { return rows.some(function (r) { return r[k]; }); }));
			show([ui.Label(name, {fontWeight: 'bold'})].concat(charts, has('low_coverage') ? [ui.Label(t('areaHollow'), SMALL)] : [],
				has('partial') ? [ui.Label(t('partialNote'), SMALL)] : [], keys, [
				ui.Chart([[t(season ? 'season_' : 'date'), t('areaClass'), t('hectares'), t('areaPercent'), t('coverage'), t('noDataHa')]]
					.concat(rows.map(function (r) {
					return [mo.stepName(r.date, step, s.season), named(r), r.ha === null ? '' : num(r.ha, 4), r.percent === null ? '' :
						num(r.percent, 3), r.coverage === null ? '' : num(r.coverage, 3), num(r.no_data_ha, 4)];
				})), 'Table')], empty, [
				ui.Label(fmt(t('areaNote'), num(scale)), SMALL), csvWidget(rows, cols, name, e)]));
		}
	}

	// The hectares of a class (LABEL, with its COLOUR) through time, ROWS: a line per region of NAMES, or with a single one a dark
	// line over the colour of the class, which may be almost white; hollow points in the steps marked low_coverage or partial
	function areaStepChart(rows, names, label, colour, season, annual) {
		var one = names.length === 1, dates = [], at = {}, low = rows.some(function (r) { return r.partial || r.low_coverage; });
		rows.forEach(function (r) {
			if (dates.indexOf(r.date) < 0) dates.push(r.date);
			at[r.region + '|' + r.date] = r;
		});
		dates.sort();
		var cols = [{id: 'date', label: t('date'), type: 'date'}];
		names.forEach(function (g, i) {
			cols.push({id: 'r' + i, label: one ? label : g, type: 'number'});
			if (low) cols.push({id: 'h' + i, type: 'string', role: 'style'});
		});
		var data = dates.map(function (d) {
			var c = [stepCell(d, season)];
			names.forEach(function (g, i) {
				var r = at[g + '|' + d];
				c.push({v: r ? r.ha : null});
				if (low) {
					c.push({v: r && r.ha !== null && (r.partial || r.low_coverage) ? 'point {' + (r.partial ? 'shape-type: diamond; size: 6; ' : '') +
						'fill-color: #ffffff; stroke-color: ' + (one ? '#404040' : seriesColour(i)) + '; stroke-width: 1.5}' : null});
				}
			});
			return {c: c};
		});
		var hAxis = dateAxis(dates, data, season, annual);
		return ui.Chart({cols: cols, rows: data}, one ? 'AreaChart' : 'LineChart', {title: label, height: 170,
			vAxis: {title: 'ha', viewWindow: {min: 0}}, hAxis: hAxis, lineWidth: 1.5, pointSize: hAxis.viewWindow ? 6 : low ? 4 : 3,
			interpolateNulls: false, legend: {position: one ? 'none' : 'right'}, colors: one ? [colour] : SERIES_COLOURS,
			series: one ? {0: {color: colour, areaOpacity: 0.75}} : {}});
	}

	// The changes of the land cover map from its year to another: the hectares of each pair of broad land covers (each
	// pair of classes in the CSV), and the changed and unchanged area of each region
	function landcoverChanges() {
		var m = mo.landcoverMap(state.areaMap), regions = state.region, geom = regions.geometry();
		var year = state.areaYear || mo.landcoverDefaultYear(m), other = state.areaOther || mo.landcoverDefaultYear(m);
		if (year === other) return message(fmt(t('areaChanges'), m.name, year, other) + ': ' + t('badYears'), true);
		var img = mo.pairs(mo.landcoverSource(m, year, geom), mo.landcoverSource(m, other, geom));
		var between = mo.mapsBetween(m, year, other);  // of CORINE: in which pairs of consecutive maps each pixel differs
		if (between.length) img = mo.withSteps(img, between.map(function (y) { return mo.landcoverSource(m, y, geom); }));
		var scale = mo.areaScale(Number(m.m), state.info.area);
		var name = fmt(t('areaChanges'), m.name, year, other);
		var id = start();
		mo.classHectares(img, regions, scale, state.info.crs).evaluate(guardedAsync(id, function (fc) {
			var byPair = between.length ? mo.splitSteps(fc.features, between) : [];
			var rows = mo.transitionRows(fc.features, m, year, other);
			var mixed = between.length ? mo.methodWarning(m, year, other, byPair, rows, state.lang) : null;
			if (mixed) mo.withNotes(runNotes, function () { mo.noteWarning(mixed, 'LandcoverMethod'); });
			var broad = mo.broadTransitions(rows, state.lang);
			var regionNames = regionsOf(rows);
			var notes = regionNames.map(function (g) {
				var ch = 0, un = 0;
				rows.forEach(function (r) {
					if (r.region !== g) return;
					if (r.from_class === r.to_class) un += r.ha; else ch += r.ha;
				});
				return ui.Label(fmt(t('areaChanged'), g, num(ch, 4), num(un, 4)));
			});
			// a chart per region: the hectares of each broad land cover of the first year by the one of the other year
			var charts = [];
			regionNames.forEach(function (g) {
				var c = mo.transitionChart(broad, g, fmt(t('areaIn'), year));
				if (!c) return;
				charts.push(ui.Chart(c.table, 'BarChart', {isStacked: true, colors: c.colours,
					title: (regionNames.length > 1 ? g + ': ' : '') + fmt(t('areaByOther'), year, other),
					hAxis: {title: t('hectares')}, vAxis: {title: fmt(t('areaIn'), year)},
					legend: {position: 'top', maxLines: 3}}));
			});
			var pairTable = between.length < 3 ? [] : [ui.Label(t('areaPairs')), ui.Chart([[t('areaMaps'), t('hectares'),
				t('areaPercent')]].concat(byPair.map(function (r) {
				return [(regionNames.length > 1 ? r.region + ': ' : '') + r.year + '-' + r.other_year, num(r.ha, 4),
					r.percent === null ? '' : num(r.percent, 3)];
			})), 'Table')];
			show([ui.Label(name, {fontWeight: 'bold'})].concat(notes).concat(pairTable).concat(charts).concat([
				ui.Chart([[t('areaFrom'), t('areaTo'), t('hectares'), t('areaPercent')]].concat(broad.map(function (r) {
					return [(regionNames.length > 1 ? r.region + ': ' : '') + r.from_label, r.to_label, num(r.ha, 4),
						r.percent === null ? '' : num(r.percent, 3)];
				})), 'Table'),
				ui.Label(t('areaBroad') + ' ' + fmt(t('areaNote'), num(scale)), SMALL),
				ui.Label(t('areaCaution'), SMALL),
				csvWidget(rows, ['region', 'map', 'year', 'other_year', 'from_class', 'from_label', 'from_landcover',
					'to_class', 'to_label', 'to_landcover', 'ha', 'percent'], name, null)]));
		}));
	}

	function areaWidgets() {
		var w = [];
		var kinds = ['landcover', 'breaks', 'trend', 'classes'].map(function (k) { return {value: k, label: t('k_' + k)}; });
		w.push(row(ui.Label(t('areaKind')), select(kinds, state.areaKind, function (v) {
			state.areaKind = v;
			render();
		}, '230px')));
		if (state.areaKind === 'landcover') {
			var maps = mo.landcoverMaps().map(function (m) { return {value: m.key, label: m.name}; });
			var m = mo.landcoverMap(state.areaMap);
			var years = mo.landcoverYears(m).slice().reverse().map(function (y) { return {value: y, label: String(y)}; });
			if (!state.areaYear || mo.landcoverYears(m).indexOf(state.areaYear) < 0) state.areaYear = mo.landcoverDefaultYear(m);
			if (!state.areaOther || mo.landcoverYears(m).indexOf(state.areaOther) < 0) state.areaOther = mo.landcoverDefaultYear(m);
			if (state.areaChangeOn && state.areaYear === state.areaOther && years.length > 1) {
				// two different years (ticked, or another map): the first one, the year before the other, as in QGIS
				var i = years.map(function (y) { return y.value; }).indexOf(state.areaOther);
				state.areaYear = years[i + 1 < years.length ? i + 1 : i - 1].value;
			}
			w.push(row(ui.Label(t('areaMap')), select(maps, state.areaMap, function (v) {
				state.areaMap = v;
				state.areaYear = null;
				state.areaOther = null;
				render();
			}, '150px'), select(years, state.areaYear, function (v) { state.areaYear = v; }, '80px')));
			var other = select(years, state.areaOther, function (v) { state.areaOther = v; }, '80px');
			other.setDisabled(!state.areaChangeOn);
			w.push(row(check(t('areaChange'), state.areaChangeOn, function (v) {
				state.areaChangeOn = v;
				render();
			}), other));
			if (state.areaChangeOn && years.length < 2) w.push(ui.Label(fmt(t('areaOneYear'), m.name), SMALL));
		} else if (state.areaKind === 'breaks') {
			w.push(row(ui.Label(t('areaBreaks')), ui.Textbox({placeholder: t('breaksHint'), value: state.areaBreaks,
				onChange: function (v) { state.areaBreaks = v; }, style: {width: '190px'}})));
			if (!entry().static) {  // a fixed layer has no steps
				w.push(row(ui.Label(t('areaStep')), select(['none'].concat(stepsOf(mo.AREA_STEPS)).map(function (v) {
					return {value: v, label: t('ac_' + v)};
				}), state.areaStep, function (v) { state.areaStep = v; })), ui.Label(t('areaStepNote'), SMALL));
			}
		} else if (state.areaKind === 'classes') {
			w.push(ui.Label(t('areaClassesNote'), SMALL));
		} else {
			w.push(ui.Label(t('areaTrendNote'), SMALL));
			fdrWidgets(w);
		}
		w.push(button(t('computeAreas'), guarded(areaByClass)));
		return (state.areaKind === 'trend' && entry().static) || (state.areaKind === 'breaks' && mo.isCategorical(entry())) ?
			disable(w) : w;
	}

	// Gradients (services.region_stats with zones, services.transect) ----------------------------------------------

	// The map of the variable, as Map (no metric for a fixed layer), and its spec
	function mapImage(geom) {
		var e = entry();
		var s = specOf(null, state.mapMetric);
		s.temporal = state.temporal;
		s.interannual = state.interannual;
		return {e: e, s: s, image: mo.image(s, geom), name: title(e, [metricName(state.mapMetric)].concat(
			e.static ? [] : [s.period.join('/')]))};
	}

	function zoneEntry() {
		var statics = mo.variables().filter(function (v) { return v.static; });
		if (!state.zoneRef) state.zoneRef = (statics.filter(function (v) { return v.index === 'ELEVATION'; })[0] || statics[0]).ref;
		return mo.byRef(state.zoneRef);
	}

	// The percentiles 25, 50 and 75 and the mean of the map in each band of a fixed layer (the elevation), over each
	// feature: a chart of the median of each band, a table and its CSV
	function zoneStatistics() {
		var e = entry();
		computed('region_stats');
		if (!ready(e)) return;
		if (mo.isCategorical(e)) return message(t('zoneNoCategorical'), true);
		if (state.zoneCover) return classZoneStatistics(e, null);  // the broad land covers of a land cover map
		var z = zoneEntry();
		if (mo.isCategorical(z)) return classZoneStatistics(e, z);  // its classes are the zones
		var cuts = mo.checkBreaks(state.zoneBreaks);
		var geom = state.region.geometry();
		var m = mapImage(geom);
		var scale = mo.autoScale(e, state.info.area);
		var zs = mo.spec({ref: z.ref, quality: qualityFor(null)});  // the zones: without the topographic correction
		mo.used(zs);  // the data of the zones, under the result (services._zone_spec)
		var zone = mo.classifyBreaks(mo.image(zs, geom, scale), cuts);
		var unit = (z.unit || '').replace(/^\[|\]$/g, '');
		var legend = mo.breakClasses(cuts, unit === 'unitless' ? '' : unit, state.lang);
		var name = fmt(t('zoneTitle'), m.name, z.index);
		var counted = state.mapMetric === 'count';  // the images counted: not the values of the data
		var id = start();
		noteLand(id, state.mapMetric);
		mo.zoneStats(m.image, zone, state.region, scale, state.info.crs, e, state.info.area).evaluate(guardedAsync(id, function (fc) {
			var rows = mo.withDataPixels(mo.zoneRows(fc.features, legend), e, scale, state.info.area);
			if (!counted) noteFewPixels(rows, e, scale);
			var regionNames = regionsOf(rows);
			var chart = [[t('zoneBand')].concat(regionNames)].concat(legend.map(function (l) {
				return [l[1]].concat(regionNames.map(function (g) {
					var r = rows.filter(function (x) { return x.region === g && x.zone === l[0]; })[0];
					return r && r.p50 !== null ? r.p50 : null;
				}));
			}));
			show([ui.Label(name, {fontWeight: 'bold'}),
				ui.Chart(chart, 'LineChart', {pointSize: 4, vAxis: {title: unitText(e, state.mapMetric,
					state.temporal === 'period' ? null : state.interannual)}}),
				ui.Chart([[t('zoneBand'), 'p25', 'p50', 'p75', metricName('mean')]].concat(rows.map(function (r) {
					return [(regionNames.length > 1 ? r.region + ': ' : '') + r.zone_label, num(r.p25), num(r.p50),
						num(r.p75), num(r.mean)];
				})), 'Table'),
				ui.Label(fmt(t('zoneNote'), num(scale)), SMALL),
				csvWidget(rows, ['region', 'zone', 'zone_label', 'zone_from', 'zone_to', 'p25', 'p50', 'p75', 'mean',
					'n_pixels'], name, e)]);
		}));
	}

	// The percentiles 25, 50 and 75 and the mean of the map in each class of the categorical layer Z (ECOREGION, BIOME)
	// with pixels in each feature (services.region_stats with zones {variable, sensor}, without breaks): a table and its
	// CSV. Without Z, in each broad land cover of the land cover map of Bands of (zones {landcover, year})
	function classZoneStatistics(e, z) {
		var geom = state.region.geometry();
		var m = mapImage(geom);
		var scale = mo.autoScale(e, state.info.area);
		var zone, name, cover;
		if (z) {
			var zs = mo.spec({ref: z.ref, quality: {}});
			mo.used(zs);  // the data of the zones, under the result (services._zone_spec)
			zone = mo.classZone(zs, geom, scale);
			name = fmt(t('zoneClassTitle'), m.name, z.index);
		} else {
			cover = mo.landcoverMapOf({landcover: state.zoneCover, year: state.zoneYear});
			zone = mo.landcoverZone(cover[0], cover[1], geom, scale);
			name = fmt(t('zoneCoverTitle'), m.name, cover[0].name + ' ' + cover[1]);
		}
		function coverErrors(done) {  // what to do when the pixels of the land cover map are too small for the region
			return function (value, error) { done(value, error && cover ? mo.zoneError(error, cover[0], scale) || error : error); };
		}
		var counted = state.mapMetric === 'count';  // the images counted: not the values of the data
		var id = start();
		noteLand(id, state.mapMetric);
		mo.zoneStats(m.image, zone, state.region, scale, state.info.crs, e, state.info.area,
			cover && mo.zoneTiles(cover[0], scale)).evaluate(coverErrors(guardedAsync(id, function (fc) {
			var rows = mo.withDataPixels(mo.classZoneRows(fc.features, z, state.lang), e, scale, state.info.area);
			if (!counted) noteFewPixels(rows, e, scale);
			var regionNames = regionsOf(rows);
			var empty = mo.emptyZones(fc.features, z, state.lang);
			show([ui.Label(name, {fontWeight: 'bold'}),
				ui.Chart([[t('areaClass'), 'p25', 'p50', 'p75', metricName('mean')]].concat(rows.map(function (r) {
					return [(regionNames.length > 1 ? r.region + ': ' : '') + r.zone_label, num(r.p25), num(r.p50),
						num(r.p75), num(r.mean)];
				})), 'Table'),
				ui.Label(fmt(t('zoneNote'), num(scale)) + (empty.length ? ' ' + fmt(t('zoneEmpty'), empty.join(', ')) : ''), SMALL),
				csvWidget(rows, ['region', 'zone', 'zone_label', 'p25', 'p50', 'p75', 'mean', 'n_pixels'], name, e)]);
		})));
	}

	// services.region_stats without zones: the statistics REGION_STATS of the map over each feature of the region, a
	// table and its CSV (a categorical layer: its classes have no mean, as with zones)
	var REGION_STATS = ['mean', 'std', 'cv', 'min', 'p5', 'p50', 'p95', 'max'];
	function regionStatistics() {
		var e = entry();
		state.statsWhole = true;  // the parameters: without zones (before computed: its parameters)
		computed('region_stats');
		if (!ready(e)) return;
		if (mo.isCategorical(e)) return message(t('zoneNoCategorical'), true);
		var geom = state.region.geometry();
		var m = mapImage(geom);
		var scale = mo.autoScale(e, state.info.area);
		var name = fmt(t('regionStatsTitle'), m.name);
		var counted = state.mapMetric === 'count';  // the images counted: not the values of the data
		var id = start();
		noteLand(id, state.mapMetric);
		mo.regionStats(m.image, state.region, scale, state.info.crs, e, state.info.area, m.s).evaluate(guardedAsync(id, function (fc) {
			var rows = mo.withDataPixels(mo.regionStatsRows(fc.features), e, scale, state.info.area);
			function shown() {
				show([ui.Label(name, {fontWeight: 'bold'}),
					ui.Chart([[t('region')].concat(REGION_STATS, ['n_pixels', 'coverage'])].concat(rows.map(function (r) {
						return [r.region].concat(REGION_STATS.map(function (k) { return num(r[k]); }), [r.n_pixels, r.coverage === undefined ? null : num(r.coverage)]);
					})), 'Table'),
					ui.Label(fmt(t('regionStatsNote'), num(scale)), SMALL),
					csvWidget(rows, ['region'].concat(REGION_STATS, ['n_pixels', 'coverage']), name, e)]);
			}
			if (counted) return shown();
			noteFewPixels(rows, e, scale);
			mo.statsLosses(m.s, rows, state.region, scale, state.info.crs, state.info.area, guardedAsync(id, function () {
				mo.withNotes(runNotes, function () { mo.lowCoverageOf(m.s, rows); });
				shown();
			}));
		}));
	}

	// The profile of the map along the LINE drawn, with the elevation: 100 segments (at least a pixel of the data)
	function profile(line) {
		var e = entry();
		computed('transect');
		if (e.problem) return message(e.problem, true);
		if (mo.isCategorical(e)) return message(t('profileCategorical'), true);
		var m = mapImage(line.buffer(1000));
		var native = Number(e.m);
		var elevation = mo.variables().filter(function (v) { return v.index === 'ELEVATION'; })[0];
		var demSpec = mo.spec({ref: elevation.ref, quality: {}});
		mo.used(demSpec);  // the elevation is on the chart too (services.transect)
		var dem = mo.image(demSpec, line.buffer(1000), 30);
		var id = start();
		ee.Dictionary({length: line.length(1), centroid: line.centroid(1).coordinates(),
			valid: ee.Dictionary(mo.inValidAreas(line)).combine(needsOpenSea(e) ? {open_sea: mo.openSea(line)} : {})}).evaluate(guardedAsync(id, function (d) {
			mo.withNotes(runNotes, function () { noteValidAreas(e, d.valid); });
			var step = Math.max(native, d.length / 100);
			var cuts = mo.transectCuts(d.length, step);
			var name = fmt(t('profileTitle'), m.name, num(d.length / 1000, 3));
			mo.transectStats(m.image, dem, line, cuts, native, mo.utmOf(d.centroid[0], d.centroid[1]))
				.evaluate(guardedAsync(id, function (fc) {
					var rows = mo.transectRows(fc.features, cuts, d.length);
					var high = !mo.flatAtSeaLevel(rows);  // over the sea, no elevation (services.transect)
					var chart = [[t('distance'), entry().index || 'value'].concat(high ? [t('elevationM')] : [])]
						.concat(rows.map(function (r) {
							return [r.distance_m / 1000, r.value].concat(high ? [r.elevation] : []);
						}));
					var axes = {0: {title: unitText(e, state.mapMetric, state.temporal === 'period' ? null : state.interannual)}};
					if (high) axes[1] = {title: t('elevationM')};
					show([ui.Label(name, {fontWeight: 'bold'}),
						ui.Chart(chart, 'LineChart', {hAxis: {title: t('distance')},
							series: high ? {1: {targetAxisIndex: 1, color: '#9e9e9e'}} : {}, vAxes: axes}),
						ui.Label(fmt(t('profileNote'), num(step)), SMALL),
						csvWidget(rows, ['distance_m', 'value'].concat(high ? ['elevation'] : [], ['lon', 'lat']), name, e)]);
				}));
		}));
	}

	function gradientWidgets() {
		var w = [];
		var statics = mo.variables().filter(function (v) { return v.static; }).map(function (v) {
			return {value: v.ref, label: v.index + ' · ' + v.sensor};
		}).concat(mo.landcoverMaps().map(function (m) {  // the broad land covers of a land cover map, of a year
			return {value: 'landcover ' + m.key, label: m.name};
		}));
		zoneEntry();
		var cut;
		if (state.zoneCover) {
			var m = mo.landcoverMap(state.zoneCover);
			if (mo.landcoverYears(m).indexOf(state.zoneYear) < 0) state.zoneYear = mo.landcoverDefaultYear(m);
			cut = select(mo.landcoverYears(m).slice().reverse().map(function (y) { return {value: y, label: String(y)}; }),
				state.zoneYear, function (v) { state.zoneYear = v; }, '80px');
		} else {
			cut = ui.Textbox({placeholder: t('breaksHint'), value: state.zoneBreaks,
				onChange: function (v) { state.zoneBreaks = v; }, style: {width: '120px'}});
		}
		w.push(row(ui.Label(t('zonesOf')), select(statics, state.zoneCover ? 'landcover ' + state.zoneCover : state.zoneRef,
			function (v) {
				var was = state.zoneCover;
				state.zoneCover = /^landcover /.test(v) ? v.slice(10) : null;
				if (!state.zoneCover) state.zoneRef = v;
				if (state.zoneCover !== was) render();  // the year of the map, or the breaks
			}, '150px'), cut));
		w.push(row(button(t('regionStats'), guarded(regionStatistics)), button(t('zoneStats'), guarded(function () {
			state.statsWhole = false;
			zoneStatistics();
		}))));
		w.push(button(t('drawLine'), function () {
			state.drawingLine = true;
			drawing.setShown(true);
			drawing.setDrawModes(['line', 'polygon']);
			drawing.setShape('line');
			message(t('drawLineHelp'));
		}));
		return w;
	}

	// Animation (services.timelapse) -------------------------------------------------------------------------------

	// The frames of the period, one per year, month or 16 days, each the metric of its images coloured between the
	// percentiles of the colour range of its own values (each frame its own range, as services.timelapse; the ends
	// given) or, with Same colours (or both ends given), from the lowest to the highest of the percentiles of the frames
	// (mo.frameUnion; if Earth Engine cannot compute them, those of a single map: mo.animationRange), as a thumbnail that plays them, its dates and its colour bar (that
	// of the frame on the map); and the GIF to download
	function timelapse() {
		var e = entry();
		computed('timelapse');
		if (!ready(e)) return;
		var s = specOf(null, state.animMetric);
		var step = state.animStep;
		var steps = mo.animationSteps(s, step);  // its errors before Earth Engine
		var cr = colourRange();
		var given = [cr.vmin !== null, cr.vmax !== null];
		var geom = state.region.geometry();
		var region = state.region;
		var name = title(e, [metricName(state.animMetric), s.period.join('/')]);
		var ramped = mo.rampEntry(e, state.animMetric, 'period');
		var unit = unitText(e, state.animMetric, null);
		var same = state.sameColours || (given[0] && given[1]);
		var id = start();
		if (same && given[0] && given[1]) {
			play(steps.map(function () { return mo.visParams(null, ramped, null, cr.vmin, cr.vmax); }),
				mo.stretchOf(cr.pcts, true, true));
		} else if (same) {
			var metric = state.animMetric;
			var alike = function (st, over) {
				var vis = mo.visParams(st, ramped, null, cr.vmin, cr.vmax);
				play(steps.map(function () { return vis; }), mo.stretchOf(cr.pcts, given[0], given[1], !st), over);
			};
			mo.frameRanges(s, region, steps, metric, rangeScale(e), cr.pcts).evaluate(function (ranges, error) {
				if (id !== run) return;
				var all = error ? null : mo.frameUnion(ranges);
				if (all) return alike(all, 'union');
				mo.percentiles(mo.animationRange(s, region, steps, metric), geom, rangeScale(e), cr.pcts).evaluate(
					function (st, wrong) {
						if (id !== run) return;
						var totals = mo.TOTALS.indexOf(String(metric).trim().toLowerCase()) >= 0;
						alike(!wrong && hasRange(st) ? st : null, totals ? 'totals' : 'whole');
					});
			});
		} else {  // each frame between the percentiles of its own values, in a single request
			mo.frameRanges(s, region, steps, state.animMetric, rangeScale(e), cr.pcts).evaluate(function (ranges, error) {
				if (id !== run) return;
				if (error || !Array.isArray(ranges)) ranges = null;
				var vises = mo.frameVis(ranges, ramped, null, cr.vmin, cr.vmax, steps.length);
				var ok = Boolean(ranges) && ranges.some(hasRange);
				play(vises, mo.stretchOf(cr.pcts, given[0], given[1], !ok), 'frames');
			});
		}

		// the animation with the colour ramp VISES of each frame, stretched as STRETCH says over OVER (stretchText)
		function play(vises, stretch, over) {
			var frames = mo.animationFrames(s, region, steps, state.animMetric, same ? vises[0] : vises);
			var params = {dimensions: 600, region: geom.bounds(1000), framesPerSecond: 1, crs: 'EPSG:3857'};
			var labels = steps.map(function (b) { return mo.frameLabel(step, b[0], b[1], state.lang, s.season); });
			function logOf(i) { return mo.isLog(ramped, vises[i].min, vises[i].max); }
			function noteOf(i) {
				stretch.log = logOf(i);
				return stretchText(stretch, over);
			}
			var bar = name + (unit ? ' ' + unit : '');
			function rangeOf(i) { return num(vises[i].min) + ' – ' + num(vises[i].max); }
			colourBar(vises[0], bar, noteOf(0), logOf(0));
			var gif = ui.Panel();
			gif.add(button(t('animGif'), function () {
				gif.clear();
				gif.add(ui.Label(t('computing'), SMALL));
				frames.getVideoThumbURL(params, function (url, err) {
					gif.clear();
					if (err) return gif.add(ui.Label(t('error') + err, {color: '#b00020'}));
					gif.add(ui.Label(t('animGif'), {fontSize: '12px'}, url));
				});
			}));
			// the time slider: a frame on the map, chosen with a slider (as the time sliders of geemap), cut to the
			// region: the white outside it (that of the thumbnail and the GIF) would hide the whole map; its range
			// beside it, and its colour bar in the legend
			var list = frames.toList(steps.length);
			var frameOf = function (i) { return ee.Image(list.get(i)).clipToCollection(region); };
			var frameLayer = ui.Map.Layer(frameOf(0), {}, labels[0]);
			map.layers().add(frameLayer);
			var current = ui.Label(labels[0], {fontSize: '12px'});
			var frameRange = ui.Label(rangeOf(0), {fontSize: '12px', color: '#555'});
			var slider = ui.Slider({min: 0, max: steps.length - 1, step: 1, value: 0, style: {stretch: 'horizontal'},
				onChange: function (i) {
					frameLayer.setEeObject(frameOf(i));
					frameLayer.setName(labels[i]);
					current.setValue(labels[i]);
					frameRange.setValue(rangeOf(i));
					if (!same) colourBar(vises[i], bar + ' · ' + labels[i], noteOf(i), logOf(i));
				}});
			var summary = same ? fmt(t('animFrames'), steps.length, num(vises[0].min), num(vises[0].max), labels.join(', ')) :
				fmt(t('animFramesEach'), steps.length, labels.map(function (l, i) {
					return l + ' (' + rangeOf(i) + ')';
				}).join(', '));
			show([ui.Label(name, {fontWeight: 'bold'}), ui.Thumbnail({image: frames, params: params}),
				ui.Label(summary, SMALL), ui.Label(noteOf(0), SMALL), ui.Label(t('animNote'), SMALL), gif]
				.concat(steps.length > 1 ?
				[ui.Label(t('animSlider'), {fontWeight: 'bold', fontSize: '12px'}), row(slider, current, frameRange)] : []));
		}
	}

	function animationWidgets() {
		var w = [];
		var steps = stepsOf(mo.ANIMATION_STEPS).map(function (x) { return {value: x, label: t('a_' + x)}; });
		w.push(row(ui.Label(t('animStep')), select(steps, state.animStep, function (v) { state.animStep = v; })));
		w.push(row(ui.Label(t('animMetric')), metricSelect(state.animMetric, function (v) { state.animMetric = v; })));
		w.push(check(t('sameColours'), state.sameColours, function (v) { state.sameColours = v; }));
		w.push(ui.Label(t('colourRangeSee'), SMALL));
		w.push(button(t('makeAnimation'), guarded(timelapse)));
		return entry().static ? disable(w) : w;  // a fixed layer without dates: no animation
	}

	// Time series and comparison of periods -------------------------------------------------------------------------

	// The cell of the day D (YYYY-MM-DD) in a chart, at its noon: the charts of the Code Editor show the day of the
	// date in UTC, so a date at the local midnight of a browser east of UTC was shown as the day before (Madrid: June
	// is «May 31»); at noon it is the same day in UTC and in the time zone of any browser between UTC-11 and UTC+12
	function dateCell(d) {
		var p = d.split('-');
		return 'Date(' + Number(p[0]) + ', ' + (Number(p[1]) - 1) + ', ' + Number(p[2]) + ', 12)';
	}

	// The axis of the dates DATES (sorted) of a chart with the rows DATA, for when only one of them has a value: the
	// charts of Earth Engine take the axis from the dates with values, and with a single one it has no width, so that
	// nothing is drawn (a line) or half a bar without its date. The axis is then the whole period, with half a step (of
	// one date, 16 days) at each side so that a bar at its ends is not cut, and the date of the value as its label. The
	// ends are texts, which Earth Engine leaves as they are and the chart reads (a number is an error); the label is in
	// milliseconds, of which Earth Engine makes a Date: of a text it makes an invalid one, and the chart fails (v0.3.144).
	// With SEASON (mo.seasonOf: annual steps of a season that crosses the new year), the labels are the names of the seasons
	// ('2022-23'), of one in every few, and not the years of the calendar, whose first of January is inside each season; and
	// with ANNUAL (the other annual steps), the years, each under its point (a season of July to October is on 1 July)
	var MOST_SEASONS = 12;
	function dateAxis(dates, data, season, annual) {
		function tick(d, name) { return {v: Date.parse(d + 'T12:00:00Z'), f: name || stepText(d, season)}; }
		var valued = [];
		data.forEach(function (r, i) {
			if (r.c.slice(1).some(function (c) { return typeof c.v === 'number' && isFinite(c.v); })) valued.push(dates[i]);
		});
		if (valued.length !== 1) {
			return season || annual ? {ticks: dates.filter(function (d, i) {
				return i % Math.ceil(dates.length / MOST_SEASONS) === 0;
			}).map(function (d) { return tick(d, season ? null : d.slice(0, 4)); })} : {};
		}
		var days = dates.map(function (d) { return Date.parse(d + 'T00:00:00Z') / 864e5; });
		var step = 32;
		days.forEach(function (d, i) { if (i) step = i === 1 ? d - days[0] : Math.min(step, d - days[i - 1]); });
		var side = Math.ceil(step / 2);
		function cell(day) { return dateCell(new Date(day * 864e5).toISOString().slice(0, 10)); }
		return {viewWindow: {min: cell(days[0] - side), max: cell(days[days.length - 1] + side)},
			ticks: [tick(valued[0])]};
	}
	// The name of the step that starts on the day D: '2022-23' with SEASON (mo.seasonOf), else its date; and the cell of D in
	// a chart, whose tooltip says it
	function stepText(d, season) { return season ? mo.stepName(d, 'annual', season) : d; }
	function stepCell(d, season) { return season ? {v: dateCell(d), f: stepText(d, season)} : {v: dateCell(d)}; }

	function regionsOf(rows) {
		var out = [];
		rows.forEach(function (r) { if (out.indexOf(r.region) < 0) out.push(r.region); });
		return out;
	}

	// The chart of the time series ROWS of the entry E: a line per region or, for the snow cover days (metric days, as
	// services.time_series gives bars), a bar per step from 0, those of the regions side by side
	function seriesChart(rows, e, name, metric, stat, season, annual) {  // METRIC, STAT: those of the panel unless given; SEASON, ANNUAL: dateAxis
		metric = metric || state.stepMetric;
		stat = stat || state.stat;
		var bars = mo.isDays(metric);
		var regions = regionsOf(rows);
		var dates = [];
		var values = {};
		rows.forEach(function (r) {
			if (dates.indexOf(r.date) < 0) dates.push(r.date);
			values[r.region + '|' + r.date] = r;
		});
		dates.sort();
		// hollow points (bars: only those of a part of the step): a column of style after that of each region
		var low = bars ? rows.some(mo.partial) : rows.some(isMarked);
		var cols = [{id: 'date', label: t('date'), type: 'date'}];
		regions.forEach(function (g, i) {
			cols.push({id: 'r' + i, label: g, type: 'number'});
			if (low) cols.push({id: 'h' + i, type: 'string', role: 'style'});
		});
		var data = dates.map(function (d) {
			var c = [stepCell(d, season)];
			regions.forEach(function (g, i) {
				var r = values[g + '|' + d];
				c.push({v: !r || r.value === undefined ? null : r.value});
				if (low) c.push({v: hollowStyle(r, seriesColour(i), bars)});
			});
			return {c: c};
		});
		var legend = {position: regions.length > 1 ? 'right' : 'none'};
		var hAxis = dateAxis(dates, data, season, annual);
		if (bars) {
			return ui.Chart({cols: cols, rows: data}, 'ColumnChart', coloured({title: name,
				vAxis: {title: axisTitle(e, metric, stat), viewWindow: {min: 0}}, legend: legend,
				hAxis: hAxis, bar: {groupWidth: '80%'}}, low));
		}
		return ui.Chart({cols: cols, rows: data}, 'LineChart', coloured({title: name,
			vAxis: {title: axisTitle(e, metric, stat)}, hAxis: hAxis, lineWidth: 1.5,
			pointSize: hAxis.viewWindow ? 6 : low ? 4 : 3, interpolateNulls: false, legend: legend}, low));
	}

	// The points of the steps with data on less than half of the region, or named by the warning of the steps in part
	// (mo.hollow), are hollow, as in charts.py: their
	// style needs the colour of their line, so the charts that have them are given the colours of the lines, those that
	// the charts take by themselves
	var SERIES_COLOURS = ['#3366cc', '#dc3912', '#ff9900', '#109618', '#990099', '#0099c6', '#dd4477', '#66aa00',
		'#b82e2e', '#316395'];
	function seriesColour(i) { return SERIES_COLOURS[i % SERIES_COLOURS.length]; }
	function coloured(options, low) {
		if (low) options.colors = SERIES_COLOURS;
		return options;
	}
	// (a diamond, or a hollow bar with BARS, for a step with only a part of its days: mo.partial)
	function hollowStyle(row, colour, bars) {
		if (!row || !(bars ? mo.partial(row) : isMarked(row))) return null;
		var style = 'fill-color: #ffffff; stroke-color: ' + colour + '; stroke-width: 1.5';
		return bars ? style : 'point {' + (mo.partial(row) ? 'shape-type: diamond; size: 6; ' : '') + style + '}';
	}
	function isMarked(row) { return mo.hollow(row) || mo.partial(row); }
	// The notes of the hollow points or bars under a chart of ROWS, if it has any (BARS: only those of a part of the
	// step): [widgets] or []
	function hollowNote(rows, bars) {
		return (!bars && rows.some(mo.hollow) ? [ui.Label(t('hollowNote'), SMALL)] : [])
			.concat(rows.some(mo.partial) ? [ui.Label(t('partialNote'), SMALL)] : []);
	}

	// The table of the time series ROWS (that of the snow cover days, under their bars): region, date, value, images
	// and valid pixels of each step, as the CSV
	function seriesTable(rows, season) {
		var cover = rows.some(function (r) { return r.coverage !== undefined; });
		return ui.Chart([[t('region'), t(season ? 'season_' : 'date'), t('value'), t('nImages'), t('validPixels')].concat(
			cover ? [t('coverage')] : [])].concat(rows.map(function (r) {
			return [r.region, stepText(r.date, season), r.value === null ? '' : num(r.value, 4), r.n_images, r.n_pixels].concat(
				cover ? [r.coverage === undefined || r.coverage === null ? '' : num(r.coverage, 3)] : []);
		})), 'Table');
	}

	// What to do with the steps that see a part of the region (min_coverage): the default, a fraction
	// (mo.MIN_COVERAGE_DEFAULT unless the parameters gave another one) or none; of the series and the analyses of its steps
	function minCoverageWidgets() {
		var given = state.minCoverage || mo.MIN_COVERAGE_DEFAULT;
		return [ui.Label(t('minCoverage'), {margin: '8px 8px 0 8px'}), select([{value: 'default', label: t('minCoverageDefault')},
			{value: 'given', label: fmt(t('minCoverageOf'), num(given * 100))}, {value: 'all', label: t('minCoverageAll')}],
			state.minCoverage === null ? 'default' : state.minCoverage ? 'given' : 'all', function (v) {
				state.minCoverage = v === 'default' ? null : v === 'given' ? given : 0;
			}, '300px'), ui.Label(t('minCoverageNote'), SMALL)];
	}
	// The check box of the comparison on common pixels (common_pixels)
	function commonPixelsBox() {
		return check(t('commonPixels'), state.commonPixels, function (v) { state.commonPixels = v; });
	}

	// The references of the yearly values without the tide, as catalog.json cites them (methods.tide), and what was done, NOTE
	// (mo.tideNote), with them: no widget without it
	var TIDE_REFERENCES = [
		['Eleveld, M. A., van der Wal, D., & van Kessel, T. (2014). Estuarine suspended particulate matter concentrations from ' +
			'sun-synchronous satellite remote sensing: Tidal and meteorological effects and biases. Remote Sensing of Environment, ' +
			'143, 204–215.', '10.1016/j.rse.2013.12.019'],
		['Bishop-Taylor, R., Sagar, S., Lymburner, L., & Beaman, R. J. (2019). Between the tides: Modelling the elevation of ' +
			"Australia's exposed intertidal zone at continental scale. Estuarine, Coastal and Shelf Science, 223, 115–128.",
			'10.1016/j.ecss.2019.03.006']
	];

	function tideSaid(note) {
		return !note ? [] : [ui.Label(note, {fontSize: '13px'}), ui.Label(t('references'), {fontSize: '12px', fontWeight: 'bold'})]
			.concat(TIDE_REFERENCES.map(function (r) {
				return ui.Label(r[0] + ' https://doi.org/' + r[1], SMALL, 'https://doi.org/' + r[1]);
			}));
	}

	// The columns of the CSV of ROWS that say what was done with the TIDE of each region (tides.columns)
	function tideColumns(rows, tide) {
		rows.forEach(function (r) {
			var of = tide.filter(function (i) { return i.region === r.region; })[0];
			r.tide_applied = of.applied ? 1 : 0;
			r.tide_r2_out = of.r2_out === null ? null : mo.pyRound(of.r2_out, 3);
			r.tide_amplitude = of.amplitude === null ? null : mo.pyRound(of.amplitude, 5);
		});
	}

	// The check box of the yearly values without the tide (services.time_series and trend_table with tide), with the annual STEP
	function tideWidgets(step) {
		if (step !== 'annual') return [];
		return [check(t('tide'), state.tide, function (v) { state.tide = v; }), ui.Label(t('tideNote'), SMALL)];
	}

	// The yearly values of S without the tide (services._tide_rows), from its daily ones, to DONE(rows, scale, tide); OTHERS: the
	// options that it refuses; LEFT_OUT: without the years that the period cuts (the trends)
	function tideSeries(s, metric, others, id, leftOut, done) {
		mo.checkTide(mo.entryOf(s), 'annual', metric, others, s.period, s.season, s.quality);
		s.quality = mo.tideQuality(mo.entryOf(s), s.quality);
		var named = [], left = mo.partialSums(s, mo.seriesBins(s, 'annual'), metric, leftOut, null, 'annual', named);
		mo.dailyDays(s, state.region.geometry(), metric).evaluate(guardedAsync(id, function (days) {
			fetchSeries(s, metric, mo.dailyBins(days), id, function (rows, scale) {
				var got;
				mo.withNotes(runNotes, function () { got = mo.tideRows(s, rows, firstDays(leftOut ? left : named), leftOut); });
				done(got.rows, scale, got.tide);
			}, null, false, {common: null, most: LIMITS.maxDays});
		}));
	}

	// The colour at F (0 to 1) along the ramp COLOURS (hex), between its two nearest colours
	function rampColour(colours, f) {
		var x = Math.max(0, Math.min(1, f)) * (colours.length - 1), i = Math.min(Math.floor(x), colours.length - 2);
		return '#' + [0, 2, 4].map(function (j) {
			var a = parseInt(colours[i].substr(j, 2), 16), b = parseInt(colours[i + 1].substr(j, 2), 16);
			var c = Math.round(a + (b - a) * (x - i));
			return (c < 16 ? '0' : '') + c.toString(16);
		}).join('');
	}

	// The time series with a line per year over the days of the year (services.time_series with doy) of the feature
	// REGION (its rows with year and doy: see computeSeries), from the oldest year (light) to the newest (dark,
	// thicker), as charts.doy_png
	function doyChart(rows, e, name, region) {
		var years = [], values = {}, days = [];
		rows.forEach(function (r) {
			if (r.region !== region) return;
			if (years.indexOf(r.year) < 0) years.push(r.year);
			if (days.indexOf(r.doy) < 0) days.push(r.doy);
			values[r.year + '|' + r.doy] = r;
		});
		years.sort();
		days.sort(function (a, b) { return a - b; });
		function colourOf(k) { return rampColour(mo.YEARS, 0.15 + 0.85 * k / Math.max(years.length - 1, 1)); }
		var low = rows.some(function (r) { return r.region === region && isMarked(r); });
		var cols = [{id: 'doy', label: t('dayOfYear'), type: 'number'}];
		years.forEach(function (y, k) {
			cols.push({id: 'y' + k, label: String(y), type: 'number'});
			if (low) cols.push({id: 'h' + k, type: 'string', role: 'style'});
		});
		var table = {cols: cols, rows: days.map(function (d) {
			var c = [{v: d}];
			years.forEach(function (y, k) {
				var r = values[y + '|' + d];
				c.push({v: !r || r.value === undefined ? null : r.value});
				if (low) c.push({v: hollowStyle(r, colourOf(k))});
			});
			return {c: c};
		})};
		var series = {};
		years.forEach(function (y, k) {
			var newest = k === years.length - 1;
			series[k] = {color: colourOf(k),
				lineWidth: newest ? 2.2 : 1, pointSize: newest ? 3 : 2};
		});
		return ui.Chart(table, 'LineChart', {title: name + ' · ' + region, interpolateNulls: true, series: series,
			hAxis: {title: t('dayOfYear'), viewWindow: {min: 1, max: 366}},
			vAxis: {title: axisTitle(e, state.stepMetric, state.stat)}});
	}

	var PROFILE_COLOURS = ['#1f77b4', '#d62728'];  // charts.PROFILE_COLOURS: the line of the left axis, of the right axis
	// the metrics between the years of the seasonal profile by day of the year, as in the QGIS plugin
	var BETWEEN = ['mean', 'median', 'min', 'max', 'p25', 'p75', 'std', 'cv'];

	// The name of the step of the year of the row R of a profile (its label, in English: 'Mar', 'Jan 17') in the language
	// of the app
	function stepName(r) {
		if (state.lang === 'en') return r.label;
		var p = r.label.split(' ');
		var month = mo.partLabel('monthly', mo.MONTH_ABBR.indexOf(p[0]) + 1, 'es');
		return p.length > 1 ? p[1] + ' ' + month.slice(0, 3) : month;
	}

	// The seasonal profile PROF (mo.doyProfile) of the feature REGION over the days of the year, a line per variable of
	// NAMES: the first on the left axis (blue), the other on the right axis (red), each axis (its title in TITLES) from
	// the minimum to the maximum of the values of its own variable and in the colour of its line when there are two, as
	// charts.doy_profile_png; titled NAME, and the feature when there are SEVERAL
	function profileChart(prof, names, titles, name, region, several) {
		var parts = [], values = {}, at = {};  // a point per step of the year (part), on its day: 29 February and 1 March
		prof.forEach(function (r) {
			if (r.region !== region) return;
			if (!at.hasOwnProperty(r.part)) {
				parts.push(r.part);
				at[r.part] = {doy: r.doy, label: stepName(r)};
			}
			values[r.variable + '|' + r.part] = r.value;
		});
		parts.sort(function (a, b) { return at[a].doy - at[b].doy || (a < b ? -1 : a > b ? 1 : 0); });
		var cols = [{id: 'doy', label: t('dayOfYear'), type: 'number'}].concat(names.map(function (n, k) {
			return {id: 'v' + k, label: n, type: 'number'};
		}));
		var data = parts.map(function (p) {
			return {c: [{v: at[p].doy, f: at[p].label}].concat(names.map(function (n) {
				var v = values[n + '|' + p];
				return {v: v === undefined ? null : v};
			}))};
		});
		var series = {}, vAxes = {};
		names.forEach(function (n, k) {
			var colour = PROFILE_COLOURS[k];
			series[k] = {targetAxisIndex: k, color: colour};
			var bare = String(titles[k]).split(' [')[0];  // two axes: each with the sensor of its variable, as services.time_series
			vAxes[k] = {title: names.length > 1 && n.indexOf(bare + ' ') === 0 ? n + titles[k].slice(bare.length) : titles[k]};
			if (names.length > 1) vAxes[k].titleTextStyle = vAxes[k].textStyle = {color: colour};
		});
		return ui.Chart({cols: cols, rows: data}, 'LineChart', {title: name + (several ? ' · ' + region : ''),
			interpolateNulls: true, lineWidth: 1.6, pointSize: 4, series: series, vAxes: vAxes, legend: {position: 'bottom'},
			hAxis: {title: t('dayOfYear'), viewWindow: {min: 1, max: 366}, ticks: mo.MONTH_STARTS.map(function (d, i) {
				return {v: d, f: partName('monthly', i + 1)};
			})}});
	}

	// Whether the series by day of the year is its seasonal profile (services.time_series with doy and interannual or
	// other_variable), not a line per year
	function isProfile() {
		return state.doy && state.step !== 'annual' && (state.doyBetween !== 'years' || state.doyOther !== 'none');
	}

	// The pixel filters of the variable of the right axis OE of a profile: those of the panel, with those unchecked only
	// because the variable of the panel measures them back on (the snow of the NDSI, for the NDVI); with a variable of
	// fixed filters in the panel (SCF, CF, data by ID: its greyed out filters are not a choice), those the user chose
	// before selecting it, or else the defaults. Never that of what OE measures (as 'auto' does in services.time_series
	// and the QGIS plugin): the NDSI on the right axis keeps its snow
	function otherQuality(oe) {
		var e = entry();
		var fixed = e && mo.fixedFilters(e);
		var q = {cloud_score: state.quality.cloud_score};
		mo.FILTERS.forEach(function (f) {
			var on = fixed ? (state.chosenQuality ? state.chosenQuality[f] : true) :
				state.quality[f] || (e && mo.measures(f, e));
			q[f] = Boolean(on) && !mo.measures(f, oe);
		});
		if (q.water && (state.quality.water === 'qa' || state.quality.water === 'permanent')) q.water = state.quality.water;  // the water chosen, as the left axis
		// the topographic correction of the panel, if both variables can have it (services._other_spec)
		if (state.quality.topographic && e && !mo.noTopographic(e) && !mo.noTopographic(oe)) q.topographic = true;
		if (state.quality.snow_ndsi && q.snow && mo.SNOW_NDSI[oe.sensor]) q.snow_ndsi = state.quality.snow_ndsi;
		// Landsat 5 and 7 harmonized and Landsat 7 after 2003, for the right axis too if it can have them
		// (harmonize: on by default in the spec, so false only when unchecked; for the right axis whatever the left
		// one can have, as services._other_spec passes false on)
		if (!state.quality.harmonize && !mo.noHarmonize(oe)) q.harmonize = false;
		if (state.quality.landsat7 && e && e.sensor === 'Landsat' && oe.sensor === 'Landsat') q.landsat7 = state.quality.landsat7;
		// the view zenith angle of the daily surface reflectance of MODIS, if the right axis can have it
		if (!mo.noViewZenith(oe) && state.quality.view_zenith !== null && state.quality.view_zenith !== undefined) {
			q.view_zenith = state.quality.view_zenith;
		}
		return q;
	}

	// Whether the entry O can go on the right axis with the metric of the panel (right_axis_ok of the QGIS plugin): with
	// the sum, only another variable whose sum is a total
	function rightAxisOk(o) {
		return state.stepMetric !== 'sum' || mo.isSummed(o);
	}

	// The spec of the variable of the right axis of a profile, computed as the variable of the panel of spec S: the same
	// period, season, pixel filters of the panel (otherQuality) and pixels of the region (where, the land cover mask),
	// with its own rules (the SCF and the CF only take the metric mean), as services._other_spec; null without it
	function otherSpec(s) {
		if (state.doyOther === 'none') return null;
		try {
			if (!rightAxisOk(mo.byRef(state.doyOther))) throw new Error(t('sumOther'));
			mo.spec({ref: state.doyOther, metric: state.stepMetric});  // its only metric (SCF, CF), before Earth Engine
			var o = mo.spec({ref: state.doyOther, period: s.period.slice(), season: s.season,
				quality: otherQuality(mo.byRef(state.doyOther)),
				metric: 'mean', where: whereArgs()});
			mo.checkDates(o, 'time series');
			mo.used(o);
			return o;
		} catch (err) {
			throw new Error(t('rightAxis') + ': ' + (err.message || String(err)));
		}
	}

	// The seasonal profile by day of the year of the variable of the panel (spec S of the entry E) and of the variable
	// of the right axis, if one is chosen, computed as the first one (services.time_series with doy, interannual and
	// other_variable): for each step of the year, the metric between the years of its values (mo.doyProfile), a line per
	// variable over the days of the year, each on its y axis (from the minimum to the maximum of its values); a
	// chart for each feature, and the CSV of the profile (its columns and those of how it was computed, as Python)
	function computeProfile(e, s) {
		var o = otherSpec(s);
		var oe = o ? mo.entryOf(o) : null;
		if (oe && !ready(oe)) return;
		var entries = [e].concat(oe ? [oe] : []);
		var names = entries.map(mo.entryName);
		if (oe && names[0] === names[1]) throw new Error(fmt(t('sameOther'), names[1]));
		noteOpenWater(e, state.stepMetric, oe);
		var between = state.doyBetween === 'years' ? 'median' : state.doyBetween;  // a right axis: the median by default
		var step = state.step, metric = state.stepMetric, stat = state.stat;
		var name = title(e, [metricName(metric) + ' ' + t('s_' + step).toLowerCase(), metricName(stat).toLowerCase(),
			fmt(t('ofTheYears'), metricName(between).toLowerCase())], names.join(' ' + t('and') + ' '));
		var id = start();
		noteLand(id, metric, oe);
		function fetch(spec, done) {  // the days with images of each variable, daily
			function go(steps) {
				fetchSeries(spec, metric, steps, id, function (rows, scale) {
					done(seenRows(mo.withMetric(spec, metric), rows, steps, step, false), scale);
				}, null, false, null, {left: []});
			}
			if (step !== 'daily') return go(mo.seriesBins(spec, step));
			mo.dailyDays(spec, state.region.geometry()).evaluate(guardedAsync(id, function (days) { go(mo.dailyBins(days)); }));
		}
		function draw(parts, scales) {
			var rows = [];
			parts.forEach(function (p, k) {
				mo.withDoy(p).forEach(function (r) {
					r.variable = names[k];
					rows.push(r);
				});
			});
			if (!rows.some(function (r) { return r.value !== null; })) return noData();
			var prof = mo.doyProfile(rows, s, step, between, names[0]);
			var titles = entries.map(function (x) { return axisTitle(x, metric, stat, between); });
			prof.forEach(function (r) {  // as the CSV of services.time_series: the sensor, unit and pixel size of each
				var k = names.indexOf(r.variable);
				r.sensor = entries[k].custom ? '' : entries[k].sensor;
				r.step = step;
				r.metric = metric;
				r.stat = stat;
				r.interannual = between;
				r.unit = mo.udunits(mo.unitOf(entries[k], metric, between, stat));
				r.scale_m = scales[k];
			});
			var note = names.length > 1 ? fmt(t('scalesNote'), num(scales[0]), names[0], num(scales[1]), names[1]) :
				fmt(t('scaleNote'), num(scales[0]));
			var regions = regionsOf(prof);
			show(regions.map(function (g) {  // each feature
				return profileChart(prof, names, titles, name, g, regions.length > 1);
			}).concat([
				ui.Label(fmt(t('doyNote'), metricName(between).toLowerCase()), SMALL),
				ui.Label(note + ' ' + t('chartHelp'), SMALL),
				csvWidget(prof, mo.PROFILE_COLUMNS.concat(mo.PROFILE_META), name, e)]));
		}
		function safely(f) {  // the errors of what runs after an answer of Earth Engine, in the results panel
			return function (rows, scale) {
				try {
					f(rows, scale);
				} catch (err) {
					message(err.message || String(err), true);
				}
			};
		}
		fetch(s, safely(function (rows, scale) {
			if (!o) return draw([rows], [scale]);
			fetch(o, safely(function (other, otherScale) { draw([rows, other], [scale, otherScale]); }));
		}));
	}

	// The time series of S (or, with PARTS, the values of each part of the year in each year: trends and comparisons)
	// over the region, or the features REGIONS (the affected area and its control ring): done(rows, scale)
	// (COUNT: the valid observations of image_count, with the statistic mean, without a minimum of coverage; ANALYSIS,
	// {common: mo.commonOf or null}: a series whose steps in part are left out later, seenRows; PART, {left: the first days of the
	// steps that lose their value before seenRows}: its warning names the filter of the lowest step, mo.withLowest)
	function fetchSeries(s, metric, steps, id, done, regions, count, analysis, part) {
		var most = (analysis && analysis.most) || LIMITS.maxSteps;
		if (steps.length > most) throw new Error(fmt(t(most === LIMITS.maxDays ? 'tooManyDays' : 'tooManySteps'), steps.length, most));
		var scale = mo.autoScale(mo.entryOf(s), state.info.area);
		mo.series(s, regions || state.region, regions ? (analysis && analysis.n) || 2 : state.info.n, metric, count ? 'mean' : state.stat, scale,
			state.info.crs, steps, function (error, rows) {
			if (id !== run) return;
			if (error) return fail(error);
			done(rows, scale);
		}, function (k, n) {
			if (id === run) message(((analysis && analysis.progress) || '') + fmt(t('progress'), k, n));
		}, count || analysis ? null : state.minCoverage, true, state.info.area, analysis && analysis.common,  // with the coverage
			part && {left: part.left, least: leastOf(Boolean(analysis))});
	}

	// The ROWS of a series of S over STEPS without the value of the steps that see a part of the region (LEFT_OUT) or with
	// it, and their warning (mo.seenInPart with the notes of the computation that is running)
	// PARTS: a list that gets those left out (partial of mo.seenInPart)
	function seenRows(s, rows, steps, step, leftOut, parts) {
		var out, least = leastOf(leftOut);
		mo.withNotes(runNotes, function () { out = mo.seenInPart(s, rows, steps, step, least, state.stat, leftOut,
			null, leftOut && state.commonPixels); });
		if (parts) out.partial.forEach(function (p) { parts.push(p); });
		return out.rows;
	}

	// The min_coverage of mo.seenInPart: that of the panel in the analyses (LEFT_OUT); a series only warns, by its default or not
	function leastOf(leftOut) {
		return leftOut ? state.minCoverage : mo.checkLeast(state.minCoverage)[0] === null ? 0 : null;
	}

	function firstDays(steps) { return steps.map(function (st) { return st[0]; }); }

	// mo.markPartial with the warnings of the computation that is running
	function markedRows(s, rows, steps, left, leftOut) {
		var out;
		mo.withNotes(runNotes, function () { out = mo.markPartial(s, rows, steps, left, leftOut); });
		return out;
	}

	// The mean of the valid observations over every pixel of the region, 0 in those without any (services._over_all): that
	// of the pixels with data, OBSERVATIONS, times their fraction COVER; null if it is not known
	function overAll(observations, cover) {
		if (cover === null || cover === undefined) return null;
		if (!cover) return 0;
		return observations === null || observations === undefined ? null : observations * cover;
	}

	// services.image_count: the images and the valid observations of the variable over the region in each step of
	// its period (and season), after the pixel filters: n_images, observations (the mean over the pixels with data of
	// their valid observations, the metric count), observations_all (over all of its pixels), coverage (the fraction of the pixels of the region with at least
	// one) and n_pixels; a bar chart of the observations, the coverage, a summary of each feature and its CSV
	function countImages() {
		var e = entry();
		computed('image_count');
		lastSeries = null;
		if (!ready(e)) return;
		if (e.static) throw new Error(t('countStatic'));
		var s = specOf(null, 'count');
		mo.checkDates(s, 'image count');
		var name = fmt(t('countTitle'), title(e, [t('s_' + state.step).toLowerCase(), s.period[0] + ' / ' + s.period[1]]));
		var id = start();
		function go(steps) {
			fetchSeries(s, 'count', steps, id, function (rows, scale) {
				rows = rows.map(function (r) {
					return {region: r.region, date: r.date, n_images: r.n_images, observations: r.value,
						observations_all: overAll(r.value, r.coverage),
						coverage: r.coverage === undefined ? null : r.coverage, n_pixels: r.n_pixels};
				});
				var season = mo.seasonOf(state.step, s.season), w = [countChart(rows, name, season, state.step === 'annual')];
				regionsOf(rows).forEach(function (g) {
					var part = rows.filter(function (r) { return r.region === g; });
					var obs = part.map(function (r) { return r.observations || 0; }).sort(function (a, b) { return a - b; });
					var covers = part.map(function (r) { return r.coverage || 0; });
					w.push(ui.Label(fmt(t('countSummary'), g, part.length, part.reduce(function (a, r) {
						return a + (r.n_images || 0);
					}, 0), part.filter(function (r) { return !r.observations; }).length, num(obs[0], 3),
						num(obs[Math.floor(obs.length / 2)], 3), num(Math.min.apply(null, covers), 3)), SMALL));
				});
				w.push(ui.Chart([[t('region'), t(season ? 'season_' : 'date'), t('nImages'), t('countAxis'), t('countAll'), t('coverage'), t('validPixels')]]
					.concat(rows.map(function (r) {
						return [r.region, stepText(r.date, season), r.n_images, r.observations === null ? '' : num(r.observations, 3),
							r.observations_all === null ? '' : num(r.observations_all, 3), r.coverage === null ? '' : num(r.coverage, 3), r.n_pixels];
					})), 'Table'));
				show(w.concat([ui.Label(t('countHelp') + ' ' + fmt(t('scaleNote'), num(scale)), SMALL),
					csvWidget(rows, ['region', 'date', 'n_images', 'observations', 'observations_all', 'coverage', 'n_pixels'], name, e)]));
			}, null, true);
		}
		if (state.step !== 'daily') return go(mo.seriesBins(s, state.step));
		mo.dailyDays(s, state.region.geometry()).evaluate(guardedAsync(id, function (days) {
			go(mo.dailyBins(days));
		}));
	}

	// The reference period of the anomalies of the panel: null (the whole period) when both boxes are empty
	function anomalyReference() {
		if (!state.anomalyStart && !state.anomalyEnd) return null;
		return [state.anomalyStart || state.period[0], state.anomalyEnd || state.period[1]];
	}

	// services.anomalies: the series of the panel (its step, metric and statistic), the z of each step against the
	// reference years and the episodes of each feature, a chart of each feature and the tables
	function computeAnomalies() {
		var e = entry();
		computed('anomalies');
		lastSeries = null;
		if (!ready(e)) return;
		var s = specOf();
		var a = mo.anomalyCheck(state.step, s.period[0], s.period[1], anomalyReference(), state.anomalyThreshold);
		var step = a[0], ref = a[1], threshold = a[2], minYears = a[3];
		var before = mo.anomalyExtended(s.period[0], ref, s.season);
		if (before) {  // a reference before the period: the series from its first day (services.anomalies)
			s.period = [mo.anomalyStart(s.period[0], ref), s.period[1]];
			mo.noteWarning(before, 'AnomalyReference');
		}
		mo.checkDates(s, 'anomalies');
		noteDrift(e, [s.period]);
		noteOpenWater(e, state.stepMetric);
		var name = fmt(t('anomalyTitle'), title(e, [metricName(state.stepMetric) + ' ' + t('s_' + step).toLowerCase(),
			metricName(state.stat).toLowerCase()]), ref[0] + ' / ' + ref[1], num(threshold));
		var wins = step === '16-day' ? mo.windows(s.period, s.season) : [];
		var id = start(), left = [];
		noteLand(id, state.stepMetric);
		function go(steps) {
			var common = null;
			if (mo.checkCommon(state.commonPixels, state.stat, step)) {
				var partOf = {};
				steps.forEach(function (st) { partOf[st[0]] = mo.anomalyPart(st[0], step, wins, s.season); });
				common = mo.commonOf(mo.withMetric(s, state.stepMetric), steps, steps.filter(function (st) {
					return st[0] >= ref[0] && st[0] <= ref[1];
				}), partOf, step);
			}
			fetchSeries(s, state.stepMetric, steps, id, function (series, scale) {
				series = markedRows(s, series, steps, left, true);  // the incomplete totals, without a value
				series = seenRows(mo.withMetric(s, state.stepMetric), series, steps, step, true);
				var named = {}, seen = {}, order = [];  // the features of the same name numbered (as services.anomalies)
				series.forEach(function (r) {
					var key = r.region + '|' + r.date;
					var k = seen[key] = (seen[key] || 0) + 1;
					var g = k === 1 ? r.region : r.region + ' (' + k + ')';
					if (!named[g]) {
						named[g] = [];
						order.push(g);
					}
					named[g].push(r);
				});
				var rows = [], episodes = [], w = [ui.Label(name, {fontWeight: 'bold'})], summaries = {};
				order.sort().forEach(function (g) {
					var out = mo.anomalyOfSeries(named[g], step, ref, threshold, minYears, wins, s.season);
					summaries[g] = out.summary;
					out.rows.forEach(function (r) { r.region = g; rows.push(r); });
					out.episodes.forEach(function (x) { x.region = g; episodes.push(x); });
					var m = out.summary;
					w.push(anomalyChart(out.rows, g, threshold, mo.signs(e), mo.seasonOf(step, s.season), step === 'annual'));
					w.push(ui.Label(fmt(t('anomalySummary'), g, m.steps_with_z, m.negative_steps, num(threshold),
						m.positive_steps, num(threshold), m.episodes, m.negative_episodes, m.positive_episodes), SMALL));
				});
				mo.withNotes(runNotes, function () {  // the warnings of its reference, with those of its period
					mo.anomalyWarnings(summaries, step, threshold, ref).forEach(function (x) { mo.noteWarning(x, 'AnomalyReference'); });
				});
				w = w.concat(hollowNote(rows));
				if (!rows.some(function (r) { return r.z !== null; })) w.push(ui.Label(t('anomalyNone'), SMALL));
				if (episodes.length) {
					w.push(ui.Label(t('episodes'), {fontWeight: 'bold'}));
					w.push(ui.Chart([t('episodeCols')].concat(episodes.map(function (x) {
						return [x.region, t('e_' + x.sign), stepText(x.start, mo.seasonOf(step, s.season)),
							stepText(x.end, mo.seasonOf(step, s.season)), x.steps, num(x.peak, 3), num(x.intensity, 3),
							num(x.mean_z, 3)];
					})), 'Table'));
					w = w.concat(episodeMapWidgets(episodes, step, ref, s.season));
				}
				show(w.concat([ui.Label(fmt(t('scaleNote'), num(scale)), SMALL),
					csvWidget(rows, mo.ANOMALY_COLUMNS.concat(rows.some(function (r) { return r.low_coverage; }) ? ['low_coverage'] : []), name, e)],
					episodes.length ? [csvWidget(episodes, mo.EPISODE_COLUMNS, name + ' · ' + t('episodes'), e)] : []));
			}, null, false, {common: common}, {left: firstDays(left)});
		}
		if (step !== 'daily') {
			left = mo.partialSums(s, mo.seriesBins(s, step), state.stepMetric, true, null, step);  // incomplete totals, left out
			return go(mo.seriesBins(s, step));
		}
		mo.dailyDays(s, state.region.geometry(), state.stepMetric).evaluate(guardedAsync(id, function (days) {
			go(mo.dailyBins(days));
		}));
	}

	// The map of an episode of the anomalies (anomalies.episode_map): the strongest (the greatest intensity) first; its button sets the dates,
	// the season and Compare with (z) of the panel, with the metric of the series, and adds the map
	function episodeMapWidgets(episodes, step, ref, season) {
		var items = mo.strongestFirst(episodes).map(function (x) { return {x: x, m: mo.episodeMap(x, step, ref, season)}; })
			.filter(function (p) { return p.m; });
		if (!items.length) return [];
		var chosen = 0;
		var choice = select(items.map(function (p, i) {
			var named = mo.seasonOf(step, season);
			return {value: i, label: stepText(p.x.start, named) + ' – ' + stepText(p.x.end, named) + ' · ' + p.x.region + ' · z ' + num(p.x.peak, 2) + ' · Σz ' +
				num(p.x.intensity, 3)};
		}), 0, function (v) { chosen = v; }, '250px');
		return [row(choice, button(t('episodeMap'), function () {
			var m = items[chosen].m;
			state.period = [m.start, m.end];
			state.other = [m.other_start, m.other_end];
			state.seasonOn = !!m.season;
			if (m.season) state.season = [m.season[0], m.season[1]];
			state.compareOn = state.zOn = true;
			state.zDetrend = false;  // as episode_maps: the z of the reference years
			state.temporal = 'period';
			state.mapMetric = state.stepMetric;
			state.mapLayer = 'index';
			render();
			addMap();
		})), ui.Label(t('episodeMapNote'), SMALL)];
	}

	// The chart of the anomalies of a feature: the z of each step as bars of COLOURS (below 0, above: mo.signs), hollow
	// those of mo.hollow, with the lines of ± the threshold (as charts.anomalies_png)
	function anomalyChart(rows, region, threshold, colours, season, annual) {
		var data = {cols: [{id: 'd', label: t(season ? 'season_' : 'date'), type: 'date'}, {id: 'z', label: 'z', type: 'number'},
			{id: 's', type: 'string', role: 'style'}, {id: 'p', label: '+' + num(threshold), type: 'number'},
			{id: 'n', label: '−' + num(threshold), type: 'number'}],
			rows: rows.map(function (r) {
				var colour = '#' + colours[r.z !== null && r.z < 0 ? 0 : 1];
				return {c: [stepCell(r.date, season), {v: r.z}, {v: mo.hollow(r) ? 'fill-color: #ffffff; stroke-color: ' + colour +
					'; stroke-width: 1' : 'color: ' + colour},
					{v: threshold}, {v: -threshold}]};
			})};
		// an axis of dates: that of texts gives each step a least width, so the last ones did not fit (2001-2023 by months ended in 2011)
		return ui.Chart(data, 'ComboChart', {title: region, seriesType: 'bars', bar: {groupWidth: '80%'}, legend: {position: 'none'},
			series: {1: {type: 'line', color: '#777', lineDashStyle: [4, 4]}, 2: {type: 'line', color: '#777',
				lineDashStyle: [4, 4]}}, vAxis: {title: 'z'},
			hAxis: dateAxis(rows.map(function (r) { return r.date; }), data.rows, season, annual)});
	}

	// The chart of image_count: the valid observations of each step as bars (those of the regions side by side) and, of
	// one region, its coverage as a line on the right axis (0 to 1)
	function countChart(rows, name, season, annual) {
		var regions = regionsOf(rows);
		// composites (16 days, monthly of MODIS...): one observation per pixel at most, so the bars are the coverage
		var composite = rows.every(function (r) { return r.observations === null || r.observations <= 1; });
		var one = regions.length === 1 && !composite, axis = composite ? t('coverage') : t('countAxis');
		var dates = [], values = {};
		rows.forEach(function (r) {
			if (dates.indexOf(r.date) < 0) dates.push(r.date);
			values[r.region + '|' + r.date] = r;
		});
		dates.sort();
		var cols = [{id: 'date', label: t('date'), type: 'date'}].concat(regions.map(function (g, i) {
			return {id: 'r' + i, label: regions.length === 1 ? axis : g, type: 'number'};
		}), one ? [{id: 'c', label: t('coverage'), type: 'number'}] : []);
		var data = dates.map(function (d) {
			return {c: [stepCell(d, season)].concat(regions.map(function (g) {
				var r = values[g + '|' + d];
				var v = r ? (composite ? r.coverage : r.observations) : null;
				return {v: v === undefined ? null : v};
			}), one ? [{v: (values[regions[0] + '|' + d] || {}).coverage}] : [])};
		});
		var options = {title: name, seriesType: 'bars', bar: {groupWidth: '80%'}, hAxis: dateAxis(dates, data, season, annual),
			vAxes: {0: {title: axis, viewWindow: composite ? {min: 0, max: 1} : {min: 0}}},
			legend: {position: regions.length === 1 ? 'bottom' : 'right'}};
		if (one) {
			options.series = {1: {type: 'line', targetAxisIndex: 1, lineWidth: 1.5, pointSize: 3}};
			options.vAxes[1] = {title: t('coverage'), viewWindow: {min: 0, max: 1}};
		}
		return ui.Chart({cols: cols, rows: data}, 'ComboChart', options);
	}

	function computeSeries() {
		var e = entry();
		computed(state.compareOn ? 'compare_series' : 'time_series');
		lastSeries = null;  // that of this one, when it comes
		if (!ready(e)) return;
		if (state.compareOn && state.ringOn) throw new Error(t('ringCompare'));
		if (state.compareOn) return compareSeries();
		var s = specOf();
		var doy = state.doy && state.step !== 'annual';  // a line per year: not with a value per year
		if (state.ringOn) {  // its errors before Earth Engine (services.time_series)
			if (doy) throw new Error(t('ringDoy'));
			var opts = ringOptions();
		}
		if (isProfile()) return computeProfile(e, s);
		noteOpenWater(e, state.stepMetric);
		var name = title(e, [metricName(state.stepMetric) + ' ' + t('s_' + state.step).toLowerCase(),
			metricName(state.stat).toLowerCase()]);
		var id = start(), left = [];  // the steps with data in only a part of their days, and the years cut
		noteLand(id, state.stepMetric);
		function go(s, steps, regions, ring) {
			fetchSeries(s, state.stepMetric, steps, id, function (rows, scale) {
				rows = markedRows(s, rows, steps, left, false);  // partial, in the rows of an incomplete total
				rows = seenRows(mo.withMetric(s, state.stepMetric), rows, steps, state.step, false);  // those in part, with their warning
				if (!rows.some(function (r) { return r.value !== null; })) return noData();
				if (ring) return checkedRing(id, opts, rows, steps, state.stepMetric, scale, function (w) { shown(rows, scale, w); });
				shown(rows, scale, []);
			}, regions, false, null, {left: []});
			function shown(rows, scale, warnings) {
				if (ring) rows = rows.concat(mo.ringDifference(rows));  // the difference affected - control
				if (doy) mo.withDoy(rows);  // the year and the day of the year of each step
				var columns = ['region', 'date', 'value', 'n_pixels', 'n_images', 'coverage'].concat(doy ? ['year', 'doy'] : [],
					['partial', 'low_coverage'].filter(function (k) { return rows.some(function (r) { return r[k]; }); }));
				var season = mo.seasonOf(state.step, s.season), bars = !doy && mo.isDays(state.stepMetric);  // the snow cover days: bars, and their table
				// the series of the region, for Query pixel at a pixel (not a line per year nor that of a ring)
				lastSeries = doy || ring ? null : {spec: s, steps: steps, metric: state.stepMetric, scale: scale, entry: e,
					left: left, season: season, annual: state.step === 'annual', name: title(e, [metricName(state.stepMetric) + ' ' + t('s_' + state.step).toLowerCase()]) + ', ' +
						steps[0][0] + '/' + steps[steps.length - 1][1]};
				show((doy ? regionsOf(rows).map(function (g) { return doyChart(rows, e, name, g); }) :  // each feature
					[seriesChart(rows, e, name, null, null, season, state.step === 'annual')]).concat(hollowNote(rows, bars), bars ? [seriesTable(rows, season)] : [],
					bars && state.step === 'daily' ? [ui.Label(t('scdDailyNote'), SMALL)] : [], ring ? [ring] : [], warnings, [
					ui.Label(fmt(t('scaleNote'), num(scale)) + ' ' + t('chartHelp'), SMALL),
					csvWidget(rows, columns, name, e)]));
			}
		}
		function steps(s, regions, ring) {
			if (state.step !== 'daily') {
				mo.partialSums(s, mo.seriesBins(s, state.step), state.stepMetric, false, null, state.step, left);  // its warnings
				return go(s, mo.seriesBins(s, state.step), regions, ring);
			}
			mo.dailyDays(s, (regions || state.region).geometry(), state.stepMetric).evaluate(guardedAsync(id, function (days) {
				go(s, mo.dailyBins(days), regions, ring);
			}));
		}
		if (state.tide && state.step === 'annual') {
			return tideSeries(s, state.stepMetric, {ring: state.ringOn, min_coverage: state.minCoverage}, id, false, function (rows, scale, tide) {
				if (!rows.some(function (r) { return r.value !== null; })) return noData();
				var season = mo.seasonOf('annual', s.season), note = mo.tideNote(tide, state.lang);
				if (note) name += ' | ' + t('tideTitle');
				tideColumns(rows, tide);
				show([seriesChart(rows, e, name, null, null, season, true)].concat(hollowNote(rows), tideSaid(note), [
					ui.Label(fmt(t('scaleNote'), num(scale)) + ' ' + t('chartHelp'), SMALL),
					csvWidget(rows, ['region', 'date', 'value', 'n_pixels', 'n_images', 'coverage', 'value_images', 'tide_applied', 'tide_r2_out',
						'tide_amplitude'].concat(['partial', 'low_coverage'].filter(function (k) { return rows.some(function (r) { return r[k]; }); })), name, e)]));
			});
		}
		if (!state.ringOn) return steps(s);
		withRing(id, steps);
	}

	// The options of the control ring of the boxes (mo.checkRing: a decimal comma too)
	function ringOptions() {
		return mo.checkRing({gap: state.ringGap.replace(',', '.'), width: state.ringWidth.replace(',', '.')});
	}

	// services._ring for the panel: the region as the affected area and its control ring (ringOptions), drawn on the map,
	// with their hectares and the range of elevation of the affected area (mo.ringInfo, mo.ringOf); then THEN(the spec
	// with the conditions of where that match the pixels of both areas, the features of both, a label of the ring)
	var ringLayer = null;  // the layer of the control ring on the map

	function withRing(id, then) {
		var opts = ringOptions();
		var regions = mo.ringZones(state.region, opts);
		mo.ringInfo(regions, opts.match, opts.strata).evaluate(guardedAsync(id, function (info) {
			var affected = regions.filter(ee.Filter.eq('name', mo.RING_NAMES[0])).geometry();
			var r = mo.ringOf(info, opts, affected), el = r.match.ELEVATION, s = specOf(null, null, null, r.where);
			var st = r.strata;
			if (ringLayer) map.layers().remove(ringLayer);  // the ring of the last run only
			ringLayer = outline(map.addLayer(regions.style({color: '4f81bd', fillColor: '4f81bd33', width: 1}), {},
				t('ringLayer')));
			// the balance of the covariates of the pixels kept of both areas (services._ring: control.balance)
			mo.ringBalance(regions, s).evaluate(guardedAsync(id, function (fc) {
				var stats = {};
				((fc || {}).features || []).forEach(function (f) { stats[f.properties.name] = f.properties; });
				var b = mo.ringBalanceOf(stats), text = Object.keys(b[0]).map(function (k) {
					var v = b[0][k];
					return k.toLowerCase() + ' ' + (v.affected === null ? '–' : num(v.affected, 3)) + ' / ' +
						(v.control === null ? '–' : num(v.control, 3)) + ', SMD ' + (v.smd === null ? '–' : num(v.smd, 3));
				}).join('; ');
				then(s, regions, ui.Panel([ui.Label(fmt(t('ringAreas'), num(r.ha.affected), num(r.ha.control), num(r.gap),
					num(r.gap + r.width)) + (el ? ' ' + fmt(t('ringMatch'), num(el[0]), num(el[1])) : '') +
					(st ? ' ' + fmt(t('ringStrata'), st.strata, num(st.elevation_step), st.aspect_classes,
						num(Math.round(100 * st.control_share)), num(Math.round(1000 * st.dropped_share) / 10)) : ''), SMALL),
					ui.Label((b[1].length ? '⚠ ' : '') + fmt(t('ringBalance'), text), b[1].length ? WARNING : SMALL)]));
			}));
		}));
	}

	// services._check_ring for the panel, once the series ROWS of the ring OPTS (ringOptions) are here: without any pixel
	// of the control with data at SCALE, an error; else THEN(the labels of the warnings: fewer than mo.RING_MIN_PIXELS, with
	// a wider ring tried in Earth Engine, and a gap smaller than the pixel). STEPS and METRIC: those of the series
	function checkedRing(id, opts, rows, steps, metric, scale, then) {
		var n = mo.ringPixels(rows), gap = mo.ringGapWarning(opts.gap, scale), best = null;
		function ready(text) {
			then([text, gap].filter(Boolean).map(function (x) { return ui.Label('⚠ ' + x, WARNING); }));
		}
		rows.forEach(function (r) { if (r.n_pixels && (!best || r.n_pixels > best.n_pixels)) best = r; });
		if (!best || n >= mo.RING_MIN_PIXELS) return ready(null);  // without data in either, the ring is not the problem
		var span = steps.filter(function (x) { return x[0] === best.date; })[0] || steps[0];
		message(t('ringWider'));
		mo.betterRing(state.region, opts, function (where) { return specOf(null, null, null, where); }, metric, scale,
			state.info.crs, span, guardedAsync(id, function (better) {
				var text = mo.ringPixelsText(n, scale, opts.gap, opts.width, better);
				if (!n) throw new Error(text);
				if (!better) gap = null;  // no width works: neither a wider gap
				ready(text);
			}));
	}

	// The check box of the control ring KEY (of the state) labelled LABEL, with the boxes of its gap and width when it is
	// on; THEN(on) after a change
	function ringWidgets(label, key, then) {
		var w = [check(t(label), state[key], function (v) {
			state[key] = v;
			if (then) then(v);
			render();
		})];
		if (state[key]) {
			w.push(row(ui.Label(t('ringGap')), box(state.ringGap, function (v) { state.ringGap = v.trim(); }, '60px'),
				ui.Label(t('ringWidth')), box(state.ringWidth, function (v) { state.ringWidth = v.trim(); }, '60px')),
				ui.Label(t('ringHelp'), SMALL));
		}
		return w;
	}

	function guardedAsync(id, f) {
		return function (value, error) {
			if (id !== run) return;
			if (error) return fail(error);
			try {
				f(value);
			} catch (e) {
				if (e.fill) return fillFirst(e, id, function () { guardedAsync(id, f)(value); });
				message(e.message || String(e), true);
			}
		};
	}

	// Values of each part of the year in each year of S: done(rows with part and year, scale)
	// (REFERENCE: only in a comparison, the spec whose years give the mean of each pixel on common pixels; in a trend, S itself.
	// The filter of the lowest step of a comparison is asked for with both periods at once, compareSeries)
	// (ZONE: {regions, progress}, the features of a zone of the trend table, in place of those of the region, and its text)
	// BESIDE: {series: mo.besideSeries(), metric}, to ask for the values of another metric at the same time.
	function seasonalSeries(s, step, metric, id, done, reference, zone, beside) {
		if (step === 'daily') throw new Error(t('dailyCompare'));
		var sbins = mo.seasonalBins(s, step), left = mo.partialStarts(s, sbins, metric, step);  // incomplete totals, left out
		var steps = sbins.map(function (b) { return [b[2], b[3]]; });
		var common = mo.checkCommon(state.commonPixels, state.stat, step) ?
			mo.commonParts(mo.withMetric(s, metric), mo.withMetric(reference || s, metric), step) : null;
		if (beside) {
			var red = mo.withMetric(s, beside.metric);
			beside.series.add(red, zone ? zone.regions : state.region, zone ? 2 : state.info.n, beside.metric, state.stat,
				mo.autoScale(mo.entryOf(s), state.info.area), state.info.crs, state.info.area, steps, sbins, common ? mo.commonParts(red, red, step) : null);
		}
		fetchSeries(s, metric, steps, id, function (rows, scale) {
			mo.withNotes(runNotes, function () { rows = mo.withParts(rows, sbins, left, s); });
			done(rows, scale, steps);
		}, zone ? zone.regions : null, false, {common: common, n: zone && state.info.n, progress: zone && zone.progress},
			reference ? null : {left: Object.keys(left)});
	}

	// seasonalSeries of S in each zone of Gradients of each feature (services.trend_table with zones): done(the rows with
	// feature, zone, zone_label, zone_from and zone_to, the region named with both, scale). VALUES(spec, rows, steps): the
	// rows of a zone that count
	function zonedSeries(s, step, metric, id, values, done, beside) {
		var of, cover, scale = mo.autoScale(mo.entryOf(s), state.info.area);
		if (state.zoneCover) {
			cover = mo.landcoverMapOf({landcover: state.zoneCover, year: state.zoneYear});
			of = {cover: cover};
		} else {
			var z = zoneEntry(), fixed = mo.isCategorical(z);
			var unit = (z.unit || '').replace(/^\[|\]$/g, '');
			of = {spec: mo.spec({ref: z.ref, quality: fixed ? {} : qualityFor(null)}), unit: unit === 'unitless' ? '' : unit,
				breaks: fixed ? null : mo.checkBreaks(state.zoneBreaks)};
			mo.used(of.spec);  // the data of the zones, under the result (services._zone_spec)
		}
		var zones = mo.trendZones(of, state.lang), out = [], small = [];
		var pixel = cover ? cover[0].m : mo.entryOf(of.spec).m;  // of the map of the zones (services._zone_pixel)
		var steps = mo.seasonalBins(s, step).map(function (b) { return [b[2], b[3]]; });
		// quality landsat7 'fill': the same steps in every zone, those of the whole region
		mo.filled(s, state.region, state.info.n, steps, {scale: scale, crs: state.info.crs, area: state.info.area},
			guardedAsync(id, function (error) {
			if (error) return fail(error);
			mo.zonesIn(zones, s, state.region, scale, state.info.crs, state.info.area).evaluate(function (fc, error) {
				if (error && cover) error = mo.zoneError(error, cover[0], scale) || error;
				guardedAsync(id, function (value) {
					var found = mo.zonesFound(value.features), legend = zones.legend(found.codes);
					var features = found.names ? mo.renamed(state.region, found.names) : state.region;
					if (!legend.length) return message(t('trendZonesNone'), true);
					var sizes = mo.zoneSizes(found.areas, Number(pixel));
					var every = {}, one = Object.keys(found.found).length === 1;
					legend.forEach(function (l) {
						Object.keys(found.found).forEach(function (f) {
							if (found.found[f].indexOf(l[0]) >= 0) every[f + ': ' + l[1]] = one ? l[1] : f + ': ' + l[1];
						});
					});
					mo.byZones(runNotes, every);  // a warning of each kind for all of them
					next(0);
					function next(i) {
						if (i === legend.length) {
							mo.zonesDone(runNotes);
							return done(out, scale, small);
						}
						var l = legend[i], mine = {}, spec = {};
						Object.keys(found.found).forEach(function (f) {
							if (found.found[f].indexOf(l[0]) < 0) return;
							mine[f + ': ' + l[1]] = f;
							var size = sizes[f][l[0]];
							if (size.small) {
								small.push({region: f, zone: l[0], zone_label: l[1], zone_ha: size.zone_ha, zone_percent: size.zone_percent, compared: size.compared});
							}
						});
						for (var k in s) spec[k] = s[k];
						spec.where = (s.where || []).concat([zones.condition(l[0])]);
						var regions = features.map(function (f) {
							return f.set('name', ee.Algorithms.String(f.get('name')).cat(': ' + l[1]));
						});
						seasonalSeries(spec, step, metric, id, function (rows, used, st) {
							rows = values(spec, rows.filter(function (r) { return mine[r.region] !== undefined; }), st);
							rows.forEach(function (r) {
								r.feature = mine[r.region];
								r.zone = l[0];
								r.zone_label = l[1];
								r.zone_from = l[2];
								r.zone_to = l[3];
								r.zone_ha = sizes[r.feature][l[0]].zone_ha;
								r.zone_percent = sizes[r.feature][l[0]].zone_percent;
								r.compared = sizes[r.feature][l[0]].compared;
							});
							out = out.concat(rows);
							next(i + 1);
						}, null, {regions: regions, progress: fmt(t('zonesProgress'), i + 1, legend.length)}, beside);
					}
				})(fc, error);
			});
		}));
	}

	function partName(step, part) {
		var label = mo.partLabel(step, part, state.lang);
		return step === 'monthly' ? label.slice(0, 3) : step === '16-day' ? mo.partKey(step, part) : label;
	}

	// The values of each year of both periods (RA and RB, the rows of seasonalSeries) of the region G as points, and the
	// mean of each period (of its row R of mo.profile) as a line over its years: as charts.comparison_png with one part
	function yearsChart(g, ra, rb, r, names, name, e, season) {
		var years = {};
		[ra, rb].forEach(function (rows, i) {
			rows.forEach(function (x) {
				if (x.region !== g) return;
				var y = years[x.year] = years[x.year] || [null, null, null, null];
				if (typeof x.value === 'number') y[i] = x.value;
				y[i + 2] = i ? r.other : r.reference;
			});
		});
		var cols = [{id: 'year', label: t(mo.crossesYear(season) ? 'season_' : 'yearAxis'), type: 'string'}].concat([names[0], names[1],
			names[0] + ', ' + t('periodMean'), names[1] + ', ' + t('periodMean')].map(function (x, i) {
			return {id: 'c' + i, label: x, type: 'number'};
		}));
		var found = Object.keys(years).map(Number), shared = false, all = [];
		for (var y = Math.min.apply(null, found); y <= Math.max.apply(null, found); y++) {  // those between the periods too
			all.push(y);
			var v = years[y] || [null, null];
			if (v[0] !== null && v[1] !== null) shared = true;
		}
		var data = all.map(function (y) {
			return {c: [{v: mo.yearName(y, season)}].concat((years[y] || [null, null, null, null]).map(function (v) { return {v: typeof v === 'number' ? v : null}; }))};
		});
		return ui.Chart({cols: cols, rows: data}, 'LineChart', {title: name,
			vAxis: {title: axisTitle(e, state.stepMetric, state.stat)}, legend: {position: 'bottom'},
			series: {0: {color: '#1f77b4', lineWidth: 0, pointSize: shared ? 12 : 7, pointShape: 'circle'},
				1: {color: '#d62728', lineWidth: 0, pointSize: 7, pointShape: 'square'},
				2: {color: '#1f77b4', lineWidth: 2, pointSize: 0},
				3: {color: '#d62728', lineWidth: 2, lineDashStyle: [6, 3], pointSize: 0}}});
	}

	function compareSeries() {
		var e = entry();
		var a = specOf(), b = specOf(state.other);
		noteDrift(e, [state.period, state.other]);
		noteOpenWater(e, state.stepMetric);
		var step = state.step;
		var names = [a.period, b.period].map(function (p) {
			return mo.yearsName(p, a.season, t('to_'));
		});
		var name = title(e, [names[0] + ' / ' + names[1], metricName(state.stepMetric).toLowerCase()]);
		var id = start();
		noteLand(id, state.stepMetric);
		seasonalSeries(a, step, state.stepMetric, id, function (ra, scale, sa) {
			seasonalSeries(b, step, state.stepMetric, id, function (rb, other, sb) {
				// both periods at once: the best step of the region may be of the other one
				ra.forEach(function (r) { r.period = 'reference'; });
				rb.forEach(function (r) { r.period = 'other'; });
				var spec = mo.bothPeriods(a, b), rows = ra.concat(rb), steps = sa.concat(sb);
				mo.withLowest(spec, state.stepMetric, rows, steps, {least: state.minCoverage}, state.region, scale, state.info.crs,
					state.info.area, guardedAsync(id, function () {
						compared(seenRows(mo.withMetric(spec, state.stepMetric), rows, steps, step, true), ra, rb, scale);
					}));
			}, a);
		}, a);
		function compared(both, ra, rb, scale) {
			rb = both.slice(ra.length);
			ra = both.slice(0, ra.length);
			ra = mo.numbered(ra);
			rb = mo.numbered(rb);
			var prof = mo.profile(ra, rb);
			prof.forEach(function (r) {
				r.key = mo.partKey(step, r.part);
				r.label = mo.partLabel(step, r.part, state.lang);
			});
			var regions = regionsOf(prof);
			var parts = mo.parts(step);
			var cols = [{id: 'part', label: t('part'), type: 'string'}];
			regions.forEach(function (g, i) {
				var prefix = regions.length > 1 ? g + ' ' : '';
				cols.push({id: 'a' + i, label: prefix + names[0], type: 'number'});
				cols.push({id: 'b' + i, label: prefix + names[1], type: 'number'});
			});
			var byKey = {};
			prof.forEach(function (r) { byKey[r.region + '|' + r.part] = r; });
			var data = parts.map(function (p) {
				var c = [{v: partName(step, p)}];
				regions.forEach(function (g) {
					var r = byKey[g + '|' + p] || {};
					c.push({v: r.reference === undefined ? null : r.reference});
					c.push({v: r.other === undefined ? null : r.other});
				});
				return {c: c};
			});
			var series = {};
			regions.forEach(function (g, i) {
				series[2 * i] = {color: regions.length > 1 ? undefined : '#1f77b4', pointShape: 'circle'};
				series[2 * i + 1] = {color: regions.length > 1 ? undefined : '#d62728', lineDashStyle: [6, 3],
					pointShape: 'square'};
			});
			// a single part (the annual step) would be two lone points: the years instead, a chart per region
			var own = prof.map(function (r) { return r.part; }).filter(function (p, i, ps) { return ps.indexOf(p) === i; });
			var charts = own.length === 1 ? regions.map(function (g) {
				return yearsChart(g, ra, rb, byKey[g + '|' + own[0]], names, regions.length > 1 ? g + ' · ' + name : name,
					e, a.season);
			}) : [ui.Chart({cols: cols, rows: data}, 'LineChart', {title: name,
				vAxis: {title: axisTitle(e, state.stepMetric, state.stat)},
				pointSize: 4, lineWidth: 1.5, series: series})];
			show(charts.concat([ui.Label(fmt(t('scaleNote'), num(scale)), SMALL), csvWidget(prof,
				['region', 'key', 'label', 'reference', 'other', 'difference', 'std_reference', 'std_other',
					'n_reference', 'n_other', 'coverage_reference', 'coverage_other'], name, e)]));
		}
	}

	function seriesWidgets() {
		var w = [];
		var steps = stepsOf(mo.STEPS).map(function (x) { return {value: x, label: t('s_' + x)}; });
		w.push(row(ui.Label(t('step')), select(steps, state.step, function (v) { state.step = v; })));
		w.push(row(ui.Label(t('stepMetric')), metricSelect(state.stepMetric, function (v) {
			var sums = state.stepMetric === 'sum' || v === 'sum';
			state.stepMetric = v;
			if (state.doy && sums) render();  // the variables of the right axis
		})));
		var stats = STATS.map(function (m) { return {value: m, label: metricName(m)}; });
		w.push(row(ui.Label(t('stat')), select(stats, state.stat, function (v) { state.stat = v; })));
		w.push(check(t('doy'), state.doy, function (v) {
			state.doy = v;
			render();
		}));
		if (state.doy) w = w.concat(doyWidgets());
		w = w.concat(ringWidgets('ringOn', 'ringOn'), minCoverageWidgets(), state.compareOn ? [] : tideWidgets(state.step));
		if (state.compareOn) w.push(commonPixelsBox());
		w.push(button(t('computeSeries'), guarded(computeSeries)));
		w.push(button(t('countImages'), guarded(countImages)));  // services.image_count
		// the standardized anomalies of the series and their episodes (services.anomalies)
		w.push(header(t('anomalies')));
		w.push(ui.Label(t('anomalyHelp'), SMALL));
		w.push(row(ui.Label(t('anomalyReference')), box(state.anomalyStart, function (v) { state.anomalyStart = v.trim(); },
			'90px'), box(state.anomalyEnd, function (v) { state.anomalyEnd = v.trim(); }, '90px')));
		w.push(row(ui.Label(t('anomalyThreshold')), box(state.anomalyThreshold, function (v) {
			state.anomalyThreshold = v.trim();
		}, '50px')));
		if (!state.compareOn) w.push(commonPixelsBox());  // above, with a comparison
		w.push(button(t('computeAnomalies'), guarded(computeAnomalies)));
		return entry().static ? disable(w) : w;  // a fixed layer without dates: no time series
	}

	// The options of the series by day of the year: the metric between the years of its seasonal profile (or a line per
	// year) and the variable of the right axis (one of the catalog with dates). A line per year is of one variable: a
	// variable on the right axis takes the median of the years, and a line per year leaves that variable out
	function doyWidgets() {
		var between = [{value: 'years', label: t('doyLines')}].concat(BETWEEN.map(function (m) {
			return {value: m, label: metricName(m)};
		}));
		var others = [{value: 'none', label: t('noOther')}].concat(variableItems().filter(function (i) {
			var o = mo.byRef(i.value);
			return !o.static && !mo.isYearly(o) && rightAxisOk(o);  // one image per year has no days of the year
		}));
		if (state.doyOther !== 'none' && !rightAxisOk(mo.byRef(state.doyOther))) state.doyOther = 'none';
		var w = [row(ui.Label(t('interannual')), select(between, state.doyBetween, function (v) {
			state.doyBetween = v;
			if (v === 'years') state.doyOther = 'none';
			render();
		})), ui.Label(t('doyOther')), select(others, state.doyOther, function (v) {
			state.doyOther = v;
			if (v !== 'none' && state.doyBetween === 'years') state.doyBetween = 'median';
			render();
		}, '320px')];  // the right axis never with the filter of what it measures (otherQuality): no conflict to note
		return w;
	}

	// Trends --------------------------------------------------------------------------------------------------------

	function enoughYears(s) {
		if (mo.windows(s.period, s.season).length < 2) throw new Error(t('fewYears'));
	}

	function trendChart(yearly, rows, step, part, e, season) {
		var regions = regionsOf(rows);
		var years = [];
		yearly.forEach(function (r) { if (r.part === part && years.indexOf(r.year) < 0) years.push(r.year); });
		years.sort();
		var low = yearly.some(function (r) { return r.part === part && mo.hollow(r); });
		var named = mo.crossesYear(season);  // '2022-23'
		var cols = [{id: 'year', label: t(named ? 'season_' : 'yearAxis'), type: 'number'}];
		var series = {};
		regions.forEach(function (g, i) {
			cols.push({id: 'v' + i, label: g, type: 'number'});
			if (low) cols.push({id: 'h' + i, type: 'string', role: 'style'});
			cols.push({id: 's' + i, label: g + ' (' + t('senLine') + ')', type: 'number'});
			series[2 * i] = {pointSize: 5, lineWidth: 0};
			series[2 * i + 1] = {pointSize: 0, lineWidth: 2, visibleInLegend: false};
		});
		// where the trend changes within the period, the line of each part of it, in the colour of the region
		var changed = regions.filter(function (g) {
			return rows.some(function (r) { return r.part === part && r.region === g && mo.changeLine(r, r.change_year) !== null; });
		});
		changed.forEach(function (g, k) {
			series[2 * regions.indexOf(g) + 1].lineDashStyle = [6, 4];
			cols.push({id: 'c' + k, label: g + ' (' + t('changeLine') + ')', type: 'number'});
			series[2 * regions.length + k] = {pointSize: 0, lineWidth: 3, color: seriesColour(2 * regions.indexOf(g)), visibleInLegend: false};
		});
		var value = {}, trend = {};
		yearly.forEach(function (r) { if (r.part === part) value[r.region + '|' + r.year] = r; });
		rows.forEach(function (r) { if (r.part === part) trend[r.region] = r; });
		var first = years.length ? years[0] : 0;
		var data = years.map(function (y) {
			var c = [named ? {v: y, f: mo.yearName(y, season)} : {v: y}];
			regions.forEach(function (g, i) {
				var r = value[g + '|' + y], tr = trend[g];
				c.push({v: !r || r.value === undefined ? null : r.value});
				if (low) c.push({v: hollowStyle(r, seriesColour(2 * i))});
				c.push({v: tr && tr.slope !== null ? tr.intercept + tr.slope * (y - first) : null});
			});
			changed.forEach(function (g) { c.push({v: mo.changeLine(trend[g], y)}); });
			return {c: c};
		});
		return ui.Chart({cols: cols, rows: data}, 'LineChart', coloured({title: t('seeChart') + ' ' +
			mo.partLabel(step, part, state.lang), vAxis: {title: axisTitle(e, state.trendMetric, state.stat)},
			hAxis: named ? {ticks: years.filter(function (y, i) { return i % Math.ceil(years.length / MOST_SEASONS) === 0; }).map(
				function (y) { return {v: y, f: mo.yearName(y, season)}; })} : {format: '####'}, series: series,
			legend: {position: regions.length > 1 ? 'right' : 'none'}}, low));
	}

	function trendTable() {
		var e = entry();
		computed('trend_table');
		if (!ready(e)) return;
		var s = specOf();
		enoughYears(s);
		noteDrift(e);
		noteOpenWater(e, state.trendMetric);
		var step = state.trendStep;
		var des = deseasonalizing();
		var first = mo.windows(s.period, s.season)[0][0];
		var name = title(e, [t('trends'), metricName(state.trendMetric).toLowerCase()].concat(testName()));
		var id = start();
		noteLand(id, state.trendMetric);
		var zoned = state.trendZones;
		if (zoned) {
			name = state.zoneCover ? fmt(t('zoneCoverTitle'), name, mo.landcoverMap(state.zoneCover).name + ' ' + state.zoneYear) :
				fmt(t(mo.isCategorical(zoneEntry()) ? 'zoneClassTitle' : 'zoneTitle'), name, zoneEntry().index);
		}
		var test = state.trendTest, extra = {'hamed-rao': ['n/n*', 'n_ratio'], 'mk-ar1': ['n/n*', 'n_ratio'], tfpw: ['r1', 'r1']}[test];
		// deseasonalize: the months of each year, then each year from them (services.trend_table)
		var unitStep = des ? 'monthly' : step;
		function values(spec, yearly, steps) {
			yearly = seenRows(mo.withMetric(spec, state.trendMetric), yearly, steps, unitStep, true);
			return yearly;
		}
		var withoutTide = null, tidal = null;
		// the trend with the other usual metric too, to know whether it depends on that choice (services._checked_metric);
		// not without the tide: the median of the images has it
		var other = state.tide && step === 'annual' ? null : mo.checkedMetric(s, state.trendMetric, step), beside = other && {series: mo.besideSeries(), metric: other};
		function shown(yearly, scale, small) {
			if (!beside) return drawn(yearly, scale, small, null);
			message(t('checkingMetric'));
			beside.series.done(function (found, error) {
				guardedAsync(id, function () {
					if (!found) mo.withNotes(runNotes, function () { mo.noteWarning(mo.otherMetricFailed(other, error, state.lang), 'Metric'); });
					drawn(yearly, scale, small, found);
				})(true);
			});
		}
		if (state.tide && step === 'annual') {
			if (zoned) throw new Error(t('tideZones'));
			tideSeries(s, state.trendMetric, {deseasonalize: des, common_pixels: state.commonPixels, min_coverage: state.minCoverage}, id, true, function (yearly, scale, tide) {
				tidal = tide;
				withoutTide = mo.tideNote(tide, state.lang);
				if (withoutTide) name += ' | ' + t('tideTitle');
				shown(yearly, scale);
			});
		} else if (zoned) zonedSeries(s, unitStep, state.trendMetric, id, values, shown, beside);
		else {
			seasonalSeries(s, unitStep, state.trendMetric, id, function (yearly, scale, steps) {
				shown(values(s, yearly, steps), scale);
			}, null, null, beside);
		}
		function drawn(yearly, scale, small, found) {
			var units = yearly;  // (deseasonalize: the months)
			var of = {}, differences = zoned ? mo.zoneDifferences(yearly.filter(function (r) { return r.compared; }), step, first, state.lang, null, null, test, des) :
				mo.regionDifferences(yearly, step, first, state.lang, null, null, test, des);  // a place and its control
			yearly.forEach(function (r) { of[r.region] = r; });
			if (des) {
				yearly = mo.deseasonalizedYears(yearly);
				if (zoned) yearly.forEach(function (r) { setZone(r); });
			}
			function setZone(r) {
				['feature', 'zone', 'zone_label', 'zone_from', 'zone_to', 'zone_ha', 'zone_percent'].forEach(function (k) { r[k] = of[r.region][k]; });
			}
			var rows = mo.trendRows(yearly, step, first, state.lang, null, null, test);
			if (found) mo.otherMetricRows(rows, found, units, other, step, first, test, des);
			var features = zoned ? yearly.map(function (r) { return r.feature; }).filter(function (f, i, all) {
				return all.indexOf(f) === i;
			}).sort() : [];
			if (zoned) {  // the columns of the zones, in their order
				rows.forEach(setZone);
				rows.sort(function (a, b) {
					return features.indexOf(a.feature) - features.indexOf(b.feature) || a.zone - b.zone || a.part - b.part;
				});
			}
			var unit = unitText(e, state.trendMetric, null, state.stat);
			mo.withNotes(runNotes, function () {
				[[mo.testWarning(test, state.lang), 'Autocorrelation'], [found ? mo.metricWarning(rows, state.trendMetric, null, unit, state.lang) : null, 'Metric'],
					[mo.ar1Warning(rows, null, test, state.lang), 'Autocorrelation'], [mo.changeWarning(rows, null, unit, s.season, state.lang), 'TrendChange'],
					[zoned ? mo.zonesAr1Warning(differences, null, state.lang) : null, 'Autocorrelation'],
					[zoned ? mo.smallZonesWarning(small.filter(function (r) { return !r.compared; }), state.lang) : null],
					[zoned ? mo.smallZonesWarning(small.filter(function (r) { return r.compared; }), state.lang) : null]].forEach(function (w) { if (w[0]) mo.noteWarning(w[0], w[1]); });
			});
			var changes = rows.some(function (r) { return mo.changeLine(r, r.change_year) !== null; });
			var cols = [t('part'), 'n', 'τ', 'Z', 'p', t('significantShort'), 'p (MK-AR1)', 'φ', unit ? 'Sen (' + unit + '/' +
				(state.lang === 'es' ? 'año' : 'year') + ')' : 'Sen'].concat(extra ? [extra[0]] : []).concat(found ? ['Sen (' + metricName(other).toLowerCase() + ')', 'p (' + metricName(other).toLowerCase() + ')'] : [])
				.concat(changes ? [t('changesAbout'), t('senUntil'), t('pUntil'), t('senSince'), t('pSince'), t('orStep')] : []);
			var regions = regionsOf(rows);
			var named = zoned || regions.length > 1;
			if (zoned) cols.unshift('ha');
			if (named) cols.unshift(t(zoned && features.length < 2 ? 'zoneBand' : 'region'));
			var table = [cols].concat(rows.map(function (r) {
				var c = [r.label, r.n, num(r.tau, 3), num(r.z, 3), num(r.p_value, 3), r.significant ? t('yes') : t('no'),
					num(r.p_ar1, 3), num(r.phi, 2), num(r.slope, 3)].concat(extra ? [num(r[extra[1]], 3)] : []).concat(found ? [num(r.slope_other, 3), num(r.p_other, 3)] : [])
					.concat(!changes ? [] : mo.changeLine(r, r.change_year) === null ? ['', '', '', '', '', ''] :
						[mo.yearName(r.change_year, s.season), num(r.slope_until, 3), num(r.p_until, 3), num(r.slope_since, 3), num(r.p_since, 3),
							r.step_year === null ? '' : mo.yearName(r.step_year, s.season)]);
				if (zoned) c.unshift(num(r.zone_ha, 3));
				if (named) c.unshift(zoned && features.length < 2 ? r.zone_label : r.region);
				return c;
			}));
			var chartPanel = ui.Panel();
			var parts = mo.parts(step);
			function showPart(p) {
				chartPanel.clear();
				chartPanel.add(trendChart(yearly, rows, step, p, e, s.season));
				hollowNote(yearly.filter(function (r) { return r.part === p; })).forEach(function (w) { chartPanel.add(w); });
			}
			var widgets = [ui.Label(name, {fontWeight: 'bold'}), ui.Chart(table, 'Table', {allowHtml: false})];
			widgets = widgets.concat(tideSaid(withoutTide));
			if (zoned || differences.length) {  // whether the zones, or the regions, differ: not read from the trend of each one
				widgets.push(ui.Label(mo.zonesNote(differences, null, state.lang, zoned ? 'zones' : 'regions'), {fontSize: '13px'}));
				if (differences.length) {
					widgets.push(ui.Label(t(zoned ? 'zoneDifferences' : 'regionDifferences'), {fontWeight: 'bold'}));
					widgets.push(ui.Chart([(features.length > 1 ? [t('region')] : []).concat([t(zoned ? 'zonePair' : 'regionPair'), t('part'), 'n', 'τ', 'p',
						t('pAdjusted'), t('significantShort'), 'p (MK-AR1, Holm)', cols[(named ? 9 : 8) + (zoned ? 1 : 0)]])].concat(differences.map(function (r) {
						return (features.length > 1 ? [r.region] : []).concat([zoned ? r.zone_label + ' − ' + r.other_zone_label : r.region + ' − ' + r.other_region, r.label, r.n,
							num(r.tau, 3), num(r.p_value, 3), num(r.p_adjusted, 3), r.significant ? t('yes') : t('no'), num(r.p_ar1_adjusted, 3),
							num(r.slope, 3)]);
					})), 'Table', {allowHtml: false}));
					widgets.push(csvWidget(differences, (zoned ? ['region', 'part', 'key', 'label', 'zone', 'zone_label', 'other_zone',
						'other_zone_label'] : ['region', 'other_region', 'part', 'key', 'label']).concat(['n', 'tau', 'z', 'p_value', 'p_adjusted', 'significant', 'slope', 'intercept', 'first_year',
						'last_year', 'n_ratio', 'r1', 'p_ar1', 'phi', 'p_ar1_adjusted']), name + ' ' + t(zoned ? 'zoneDifferences' : 'regionDifferences'), e));
				}
			}
			if (parts.length > 1) {
				widgets.push(row(ui.Label(t('seeChart')), select(parts.map(function (p) {
					return {value: p, label: mo.partLabel(step, p, state.lang)};
				}), parts[0], showPart)));
			}
			widgets.push(chartPanel);
			widgets.push(ui.Label(fmt(t('scaleNote'), num(scale)), SMALL));
			if (tidal) tideColumns(rows, tidal);
			widgets.push(csvWidget(rows, (zoned ? ['region', 'feature', 'zone', 'zone_label', 'zone_from', 'zone_to', 'zone_ha', 'zone_percent'] : ['region'])
				.concat(['key', 'label', 'n', 'tau', 'z', 'p_value', 'significant', 'slope', 'intercept', 'first_year', 'last_year',
					'n_ratio', 'r1', 'p_ar1', 'phi', 'p_change', 'change_year', 'slope_until', 'p_until', 'value_until', 'slope_since',
					'p_since', 'value_since', 'step_year']).concat(found ? ['other_metric', 'slope_other', 'p_other'] : [], tidal ? ['tide_applied', 'tide_r2_out', 'tide_amplitude'] : []), name, e));
			show(widgets);
			showPart(parts[0]);
		}
	}

	// The years that the reference of a z needs (services._compared_gaps)
	function zYears() { return state.zDetrend ? Math.max(mo.ZMIN_YEARS, mo.DETREND_MIN_YEARS) : mo.ZMIN_YEARS; }

	// The years with data that each pixel of the map of the trend of PART of STEP of S needs (least: the box, or
	// mo.defaultMinYears) and those that it can have (years), without the steps LEFT out (their first days)
	function trendYears(s, step, part, des, left) {
		var years = mo.trendYears(s, step, part, left, des);
		return {least: mo.checkMinYears(String(state.trendMinYears || '').trim(), years), years: years};
	}

	// The warnings of the map of a trend: its years or months with a gap of the collection (services._gaps) and the
	// pixels that it leaves out, with data in fewer years than they need (trendYears; services._few_years); then THEN with
	// the years that they need. ALL: the map of the years with data itself, from 2 on
	function trendNotes(s, step, part, des, all, id, then) {
		var geom = state.region.geometry(), e = mo.entryOf(s), unit = des ? 'monthly' : step;
		var red = mo.withMetric(s, state.trendMetric), bins = mo.seasonalBins(s, unit).filter(function (b) {
			return des || b[0] === part;
		});
		// the incomplete sums, whose warning is that of trendImage
		var kept = mo.withNotes(mo.noNotes(), function () { return mo.partialStarts(red, bins, red.metric, unit); });
		var steps = bins.filter(function (b) { return !kept[b[2]]; }).map(function (b) { return [b[2], b[3]]; });
		mo.gapsOf(red, geom, steps, true, function (gaps) {
			if (id !== run) return;
			var left = Object.keys(kept).concat(gaps.map(function (st) { return st[0]; })), tm;
			try {
				if (left.length && mo.trendYears(s, step, part, left, des) < 2) throw new Error(t('fewWhole'));
				tm = trendYears(s, step, part, des, left);
			} catch (error) {
				return message(error.message, true);
			}
			var short = mo.shortTrendText(tm.years, state.lang);
			var liberal = mo.testWarning(state.trendTest, state.lang);
			mo.withNotes(runNotes, function () { [[short], [liberal, 'Autocorrelation']].forEach(function (w) { if (w[0]) mo.noteWarning(w[0], w[1]); }); });
			if (all && !String(state.trendMinYears || '').trim()) tm.least = 2;
			if (tm.least <= 2) return guardedAsync(id, function (least) { then(least, tm.years); })(tm.least);
			var scale = Number(e.m), sample = rangeScale(e) > scale ? mo.FDR_POINTS : null;
			mo.fewYears(mo.trendImage(s, geom, step, part, state.trendMetric, 1, state.trendTest, des), state.region, scale,
				tm.least, sample).evaluate(function (counts, error) {
				if (id !== run) return;
				var info = mo.fewYearsInfo(error ? null : counts, tm.least, scale, sample);  // the map is still there
				var text = mo.fewYearsText(info, tm.years, state.lang);
				if (text) mo.withNotes(runNotes, function () { mo.noteWarning(text); });
				guardedAsync(id, function (least) { then(least, tm.years); })(tm.least);
			});
		});
	}

	function trendMap() {
		var e = entry();
		computed('trend_map');
		if (!ready(e)) return;
		var s = specOf();
		enoughYears(s);
		noteDrift(e);
		var step = state.trendStep;
		var part = step === 'annual' ? 0 : state.trendPart;
		if (step === '16-day' && part > 23) part = 23;
		var geom = state.region.geometry();
		var q = mo.checkFdr(state.fdr);  // before Earth Engine
		trendYears(s, step, part, deseasonalizing());  // its errors before Earth Engine
		function trendOf(least) {
			return mo.trendImage(s, geom, step, part, state.trendMetric, least, state.trendTest, deseasonalizing());
		}
		var trend = trendOf(2);  // its errors and warnings
		var cr = colourRange();  // tau and p_value keep their fixed ramps
		var id = start();
		noteLand(id, state.trendMetric);
		var alpha = !q && state.significant ? 0.05 : null;
		// the false discovery rate of Benjamini-Hochberg: first its threshold p*, from the p-values of the region
		// every pixel of the data, or in a bigger region those under FDR_POINTS random points: never bigger pixels
		// (computed from averaged inputs) nor averaged p-values (as trends.FDR_PIXELS)
		var fdrScale = Number(e.m), fdrSample = rangeScale(e) > fdrScale ? mo.FDR_POINTS : null;
		trendNotes(s, step, part, deseasonalizing(), state.output === 'n', id, function (least) {
			trend = mo.withNotes(mo.noNotes(), function () { return trendOf(least); });
			if (!q) return draw(alpha ? trend.updateMask(trend.select('p_value').lt(alpha)) : trend, null);
			mo.fdrHistogram(trend, geom, fdrScale, fdrSample).evaluate(guardedAsync(id, function (h) {
				var info = mo.bhThreshold(mo.fdrCounts(h), q);
				info.scale = fdrScale;
				if (fdrSample) info.sampled = true;
				draw(mo.fdrApply(trend, info), mo.fdrNote(info, state.lang), info.m && !info.p_star ? info : null);
			}));
		});
		function draw(img, fdrNote, nothing) {  // NOTHING: the threshold that no pixel passes (services._nothing)
		img = img.clipToCollection(state.region);
		var output = state.output;
		var band = img.select(output);
		var name = title(e, [mo.partLabel(step, part, state.lang), t('o_' + output)].concat(testName(),
			fdrNote ? [fdrNote] : []));
		var value = unitText(e, state.trendMetric);
		var unit = output === 'slope' ? (value ? value + ' / ' + (state.lang === 'es' ? 'año' : 'year') : '') :
			output === 'intercept' ? value : '';
		// STATS: the pixels without data, unless only the significant ones are drawn (services.trend_map)
		function add(vis, stretch, stats) {
			map.addLayer(band, vis, name);
			colourBar(vis, name + (unit ? ' ' + unit : ''), stretchText(stretch, 'map'));
			var none = alpha || q ? '' : mo.noDataText(mo.noData(s, stats, 'trend'), state.lang);
			if (none) legend.add(ui.Label(none, {fontSize: '11px', color: '#555', margin: '2px 0 0 0', maxWidth: '220px'}));
			show([ui.Label(name, {fontWeight: 'bold'}), downloadWidget(img, e, mo.OUTPUTS, name)]);
		}
		function empty(info) {
			emptyLegend(name);
			show([ui.Label(name, {fontWeight: 'bold'}), ui.Label('⚠ ' + mo.nothingText(info, state.lang), WARNING)]);
		}
		// with p < alpha, whether no pixel has it: asked when no value came for the colours, or none was asked for
		function unlessEmpty(then) {
			if (!alpha) return then();
			mo.nothingHistogram(trend, geom, fdrScale, alpha, fdrSample).evaluate(guardedAsync(id, function (h) {
				var info = mo.nothingSignificant(mo.fdrCounts(h), alpha, fdrScale, fdrSample);
				if (info) empty(info);
				else then();
			}));
		}
		if (nothing) return empty(nothing);
		var fixed = mo.trendVis(output, null, null, mo.diverging(e));
		if (fixed && output !== 'slope' && output !== 'z' && output !== 'n') {
			return unlessEmpty(function () { add(fixed, {method: 'fixed'}); });
		}
		var entryRamp = mo.linearEntry(mo.rampEntry(e, state.trendMetric));
		// as services.trend_map: the slope and z symmetric around 0, the ends given over that
		function withGiven(vis) {
			var out = {min: cr.vmin !== null ? cr.vmin : vis.min, max: cr.vmax !== null ? cr.vmax : vis.max,
				palette: vis.palette};
			var ends = mo.ordered(out.min, out.max, cr.vmin !== null, cr.vmax !== null, 'the ' + output);
			out.min = ends[0];
			out.max = ends[1];
			return out;
		}
		if (cr.vmin !== null && cr.vmax !== null) {
			var chosen = withGiven(fixed || mo.visParams(null, entryRamp));
			return unlessEmpty(function () { add(chosen, mo.stretchOf(cr.pcts, true, true)); });
		}
		mo.percentiles(band, geom, rangeScale(e), cr.pcts, true, mo.whereMask(s, geom, rangeScale(e))).evaluate(guardedAsync(id, function (stats) {
			var ok = hasRange(stats);
			var auto = mo.visParams(ok ? stats : null, entryRamp);
			var stretch = mo.stretchOf(cr.pcts, cr.vmin !== null, cr.vmax !== null, !ok);
			stretch.symmetric = (output === 'slope' || output === 'z') &&
				(stretch.method === 'percentiles' || stretch.method === 'mixed');
			function draw() {
				add(withGiven(mo.trendVis(output, auto.min, auto.max, mo.diverging(e)) || auto), stretch, stats);
			}
			if (ok) draw();
			else unlessEmpty(draw);  // an end given has no other end to be compared with in an empty map
		}));
		}
	}

	// the trend test in the titles (none for Mann-Kendall), and the years from their months
	function testName(alone) {
		return (state.trendTest === 'mk' ? [] : [t('tt_' + state.trendTest).replace(/ \(.*\)$/, '')])
			.concat(!alone && state.deseasonalize && state.trendStep === 'annual' ? [t('deseasonalized')] : []);
	}

	// Each year from its months (services.trend_table and trend_map with deseasonalize): only with the annual step (its
	// box is only there with it: with another step it is not used)
	function deseasonalizing() {
		return Boolean(state.deseasonalize) && state.trendStep === 'annual';
	}

	// the false discovery rate q of Benjamini-Hochberg of the trend map and of the classes of a trend, in the panel W
	function fdrWidgets(w) {
		w.push(row(check(t('fdr'), Boolean(state.fdr), function (v) {
			state.fdr = v ? (String(state.fdrQ || '').trim() || '0.1') : null;  // checked by mo.checkFdr
			if (v && state.significant) {
				state.significant = false;
				render();
			}
		}), box(state.fdrQ, function (v) {
			state.fdrQ = v;
			if (state.fdr) state.fdr = v;  // checked when it is computed (mo.checkFdr)
		}, '50px')));
		w.push(ui.Label(t('fdrNote'), SMALL));
	}

	function trendWidgets() {
		var w = [];
		var steps = stepsOf(mo.TREND_STEPS).map(function (x) { return {value: x, label: t('p_' + x)}; });
		w.push(row(ui.Label(t('parts')), select(steps, state.trendStep, function (v) {
			state.trendStep = v;
			render();
		})));
		w.push(row(ui.Label(t('yearMetric')), metricSelect(state.trendMetric, function (v) { state.trendMetric = v; })));
		var tests = mo.TREND_TESTS.map(function (x) { return {value: x, label: t('tt_' + x)}; });
		w.push(row(ui.Label(t('trendTest')), select(tests, state.trendTest, function (v) { state.trendTest = v; })));
		w.push(ui.Label(t('trendTestNote'), SMALL));
		if (state.trendStep === 'annual') {  // the monthly and 16-day steps compare each part of the year with itself
			w.push(check(t('deseasonalize'), state.deseasonalize, function (v) { state.deseasonalize = v; }));
			w.push(ui.Label(t('deseasonalizeNote'), SMALL));
		}
		w = w.concat(minCoverageWidgets(), [commonPixelsBox()], tideWidgets(state.trendStep));
		w.push(check(t('trendZones'), state.trendZones, function (v) { state.trendZones = v; }));
		w.push(ui.Label(t('trendZonesNote'), SMALL));
		w.push(button(t('trendTable'), guarded(trendTable)));
		if (state.trendStep !== 'annual') {
			var parts = mo.parts(state.trendStep).map(function (p) {
				return {value: p, label: mo.partLabel(state.trendStep, p, state.lang)};
			});
			if (state.trendPart > parts.length) state.trendPart = 1;
			w.push(row(ui.Label(t('trendPart')), select(parts, state.trendPart, function (v) { state.trendPart = v; })));
		}
		var outputs = mo.OUTPUTS.map(function (o) { return {value: o, label: t('o_' + o)}; });
		w.push(row(ui.Label(t('output')), select(outputs, state.output, function (v) { state.output = v; }, '190px')));
		w.push(row(ui.Label(t('minYears')), box(state.trendMinYears, function (v) { state.trendMinYears = v.trim(); }, '50px')));
		w.push(ui.Label(t('minYearsNote'), SMALL));
		w.push(check(t('significant'), state.significant, function (v) {
			state.significant = v;
			if (v && state.fdr) {  // one threshold of the p-values: p < 0.05 or the false discovery rate
				state.fdr = null;
				render();
			}
		}));
		fdrWidgets(w);
		w.push(ui.Label(t('colourRangeSee'), SMALL));
		w.push(button(t('trendMap'), guarded(trendMap)));
		return entry().static ? disable(w) : w;  // a fixed layer without dates: no trends
	}

	// The references of LandTrendr shown with the change map, as catalog.json cites them (methods of breaks_map)
	var LANDTRENDR_REFERENCES = [
		['Kennedy, R. E., Yang, Z., & Cohen, W. B. (2010). Detecting trends in forest disturbance and recovery using yearly ' +
			'Landsat time series: 1. LandTrendr — Temporal segmentation algorithms. Remote Sensing of Environment, 114(12), ' +
			'2897–2910.', '10.1016/j.rse.2010.07.008'],
		['Kennedy, R. E., Yang, Z., Gorelick, N., Braaten, J., Cavalcante, L., Cohen, W. B., & Healey, S. (2018). ' +
			'Implementation of the LandTrendr algorithm on Google Earth Engine. Remote Sensing, 10(5), 691.', '10.3390/rs10050691']
	];

	// The change map of LandTrendr (services.breaks_map) ----------------------------------------------------------------

	function changeWidgets() {
		var w = [ui.Label(t('changesHelp'), SMALL)];
		function options(names, key) {
			return names.map(function (x) { return {value: x, label: t(key + x)}; });
		}
		function written(key, width) {
			return box(state[key], function (v) { state[key] = v.trim(); }, width || '50px');
		}
		w.push(row(ui.Label(t('yearMetric')), metricSelect(state.changeMetric, function (v) { state.changeMetric = v; })));
		w.push(row(ui.Label(t('changeDirection')), select(options(mo.CHANGE_DIRECTIONS, 'changeDir_'), state.changeDirection,
			function (v) { state.changeDirection = v; })));
		w.push(row(ui.Label(t('changeMin')), written('changeMin')));
		w.push(ui.Label(t('changeMinNote'), SMALL));
		w.push(row(ui.Label(t('changeSort')), select(options(mo.CHANGE_SORTS, 'changeSort_'), state.changeSort,
			function (v) { state.changeSort = v; })));
		w.push(row(ui.Label(t('changeDuration')), written('changeDuration')));
		w.push(ui.Label(t('changeDurationNote'), SMALL));
		w.push(row(ui.Label(t('changeStart')), written('changeFirst'), written('changeLast')));
		w.push(row(ui.Label(t('changeSegments')), written('changeSegments', '40px')));
		w.push(row(ui.Label(t('changeRecovery')), written('changeRecovery'), ui.Label(t('changePval')), written('changePval')));
		w.push(ui.Label(t('changeOptionsNote'), SMALL));
		w.push(button(t('changeMap'), guarded(changeMap)));
		return entry().static ? disable(w) : w;  // a fixed layer without dates: no changes
	}

	// The options written in the section, checked (mo.checkChanges) in a period of the years FIRST to LAST
	function changeOptions(first, last) {
		var years = [state.changeFirst, state.changeLast];
		if (Boolean(years[0]) !== Boolean(years[1])) throw new Error(t('changeBoth'));
		return mo.checkChanges({direction: state.changeDirection, sort: state.changeSort, min_magnitude: state.changeMin,
			max_duration: state.changeDuration, change_years: years[0] ? years : null, max_segments: state.changeSegments,
			recovery_threshold: state.changeRecovery, pval_threshold: state.changePval}, first, last);
	}
	function periodYears(period) {
		return period.map(function (d) { return Number(String(d).slice(0, 4)); });
	}

	function changeMap() {
		var e = entry();
		computed('breaks_map');
		if (!ready(e)) return;
		var s = specOf(), span = periodYears(s.period);
		if (s.season && s.season[0] > s.season[1]) throw new Error(t('changeSeason'));
		var o = changeOptions(span[0], span[1]);  // its errors before Earth Engine
		mo.checkDates(s, 'breaks map');
		noteDrift(e);
		var geom = state.region.geometry(), red = mo.withMetric(s, state.changeMetric);
		var yearly = mo.yearlyImages(s, geom, 'annual', 0, state.changeMetric);  // its errors and warnings
		var starts = mo.seasonalBins(red, 'annual').filter(function (b) {
			return yearly.some(function (y) { return y[0] === b[1]; });
		});
		var id = start();
		// the years with a gap of the collection, left out (services._gaps)
		mo.gapsOf(red, geom, starts.map(function (b) { return [b[2], b[3]]; }), true, guardedAsync(id, function (gaps) {
			var out = gaps.map(function (st) { return st[0]; });
			var kept = starts.filter(function (b) { return out.indexOf(b[2]) < 0; }).map(function (b) { return b[1]; });
			if (kept.length < mo.LANDTRENDR.minObservationsNeeded) changeOptions(1, kept.length);  // its error
			var img = mo.changeImage(yearly.filter(function (y) { return kept.indexOf(y[0]) >= 0; }), o)
				.clipToCollection(state.region);
			var scale = mo.defaultScale(Number(e.m), state.info.area, mo.CHANGE_PIXELS);
			mo.classHectares(mo.changeCodes(img), ee.FeatureCollection([ee.Feature(geom)]), scale, state.info.crs)
				.evaluate(guardedAsync(id, function (fc) {
					showChanges(img, mo.changeSummary(fc.features), o, kept, e, scale);
				}));
		}));
	}

	// The map of the first year of the change of the image IMG (mo.changeImage), and its summary FOUND: when the abrupt and
	// the gradual changes started, and the hectares of each year
	function showChanges(img, found, o, years, e, scale) {
		mo.withNotes(runNotes, function () {
			mo.changeWarnings(o, years.length, found, state.lang, years[years.length - 1]).forEach(function (text) { mo.noteWarning(text, 'Breaks'); });
		});
		if (!found.modelled_ha) return noData();
		var what = [t('changeSort_' + o.sort), t('changeDir_' + o.direction).split(' (')[0]].join(', ');
		var name = title(e, [t('changeMap'), what].concat(o.max_duration ? ['≤ ' + o.max_duration + ' ' +
			(state.lang === 'es' ? 'años' : 'years')] : [], o.min_magnitude ? ['≥ ' + num(o.min_magnitude)] : [],
			o.change_years ? [o.change_years.join('-')] : [], [years[0] + '-' + years[years.length - 1]]));
		if (!found.starts.length) {
			legend.clear();
			return show([ui.Label(name, {fontWeight: 'bold'}), ui.Label('⚠ ' + t('changeNone'), WARNING)]);
		}
		var bands = mo.changeBands(img);
		var vis = {bands: ['year'], min: found.first, max: Math.max(found.last, found.first + 1), palette: mo.YEARS};
		map.addLayer(bands, vis, name);
		var opens = mo.openStart(found);  // «≤ 1986»: the start of those changes was not seen
		colourBar(vis, name, t('changeLegend') + (opens ? fmt(t('changeOpen'), '≤ ' + found.first) : ''), false,
			opens ? '≤ ' + found.first : null);
		function hectares(x) { return x >= 10 ? bigNum(x) : num(x, 2); }
		var said = [fmt(t('changeWith'), hectares(found.ha), Math.round(100 * found.ha / found.modelled_ha),
			hectares(found.no_vertex_ha))];
		['abrupt_ha', 'gradual_ha'].forEach(function (kind) {
			if (!found[kind]) return;
			said.push(fmt(t('changeWhen_' + kind), hectares(found[kind]), mo.mainYears(found, kind, 3).map(function (r) {
				return mo.changeYearsText(r) + ' (' + hectares(r[kind]) + ' ha)';
			}).join(', ')));
		});
		var unseen = found.from_first_ha > 0;  // its column only if there are any
		if (unseen) {
			said.push(fmt(t('changeUnseen'), hectares(found.from_first_ha), Math.round(100 * found.from_first_share)));
		}
		var table = [[t('changeYear'), t('hectares'), t('changeAbrupt'), t('changeGradual')].concat(
			unseen ? [t('changeFromFirst')] : [])].concat(found.starts.map(function (r) {
				return [r.years].concat([r.ha, r.abrupt_ha, r.gradual_ha].concat(unseen ? [r.from_first_ha] : []).map(function (x) { return num(x, 4); }));
			}));
		show([ui.Label(name, {fontWeight: 'bold'})].concat(said.map(function (x) { return ui.Label(x); }), [
			ui.Chart(table, 'Table'), ui.Label(t('changeNote'), SMALL), ui.Label(fmt(t('scaleNote'), num(scale)), SMALL),
			ui.Label(t('references'), {fontSize: '12px', fontWeight: 'bold'})].concat(LANDTRENDR_REFERENCES.map(function (r) {
				return ui.Label(r[0] + ' https://doi.org/' + r[1], SMALL, 'https://doi.org/' + r[1]);
			}), [
			csvWidget(found.starts, ['years', 'ha', 'abrupt_ha', 'gradual_ha'].concat(unseen ? ['from_first_ha'] : []), name, e),
			downloadWidget(bands, e, mo.CHANGE_BANDS, name)])));
	}

	// Recovery after a disturbance (services.recovery_metrics) ---------------------------------------------------------

	function recoveryWidgets() {
		var w = [ui.Label(t('recHelp'), SMALL)];
		w.push(row(ui.Label(t('recEvent')), box(state.recoveryEvent, function (v) { state.recoveryEvent = v.trim(); })));
		var steps = stepsOf(Object.keys(mo.STEPS_PER_YEAR)).map(function (x) { return {value: x, label: t('s_' + x)}; });
		w.push(row(ui.Label(t('step')), select(steps, state.recoveryStep, function (v) { state.recoveryStep = v; })));
		w.push(row(ui.Label(t('recReference')), box(state.recoveryRef, function (v) { state.recoveryRef = v.trim(); },
			'40px'), ui.Label(t('recEquilibrium')), box(state.recoveryEq, function (v) { state.recoveryEq = v.trim(); },
			'50px')));
		var directions = ['auto'].concat(mo.RECOVERY_DIRECTIONS).map(function (x) {
			return {value: x, label: t('recDir_' + x)};
		});
		w.push(row(ui.Label(t('recDirection')), select(directions, state.recoveryDirection, function (v) {
			state.recoveryDirection = v;
		})));
		w.push(ui.Label(t('recDirectionNote'), SMALL));
		// the control area: a ring around the region, or else the region chosen when its button is pressed, as the
		// offset region of the burn severity (services.recovery_metrics: ring, or affected and control)
		w = w.concat(ringWidgets('recRing', 'recoveryRing', function (v) {
			if (v) state.recoveryControl = state.recoveryName = null;
		}));
		if (state.recoveryRing) {
			w.push(ui.Label(t('recRingNote'), SMALL));
		} else {
			w.push(ui.Label(state.recoveryControl ? fmt(t('recControlIs'), state.recoveryName) : t('recControlNone'),
				SMALL));
			var use = button(t('recControlUse'), function () {
				if (regionWaits()) return;
				if (!state.region) return message(t('noRegion'), true);
				state.recoveryControl = state.region;
				state.recoveryName = state.regionName;
				render();
			});
			w.push(state.recoveryControl ? row(use, button(t('recControlClear'), function () {
				state.recoveryControl = state.recoveryName = null;
				render();
			})) : use);
		}
		w = w.concat(minCoverageWidgets(), [commonPixelsBox()]);
		w.push(button(t('computeRecovery'), guarded(computeRecovery)));
		return entry().static ? disable(w) : w;  // a fixed layer without dates: no series
	}

	// The series of the affected region (and of the control, as the features affected and control of one collection)
	// with the step, metric, statistic and pixels of the time series, then the metrics in the browser (mo.recoveryOf)
	function computeRecovery() {
		var e = entry();
		computed('recovery_metrics');
		if (!ready(e)) return;
		var s = specOf();
		var c = mo.recoveryCheck(state.recoveryStep, state.recoveryEvent, s.period[0], s.period[1], state.recoveryRef,
			state.recoveryEq, s.season);
		var direction = state.recoveryDirection === 'auto' ? null : state.recoveryDirection;
		mo.checkDates(s, 'recovery metrics');
		noteDrift(e);
		noteOpenWater(e, state.stepMetric);
		var ring = state.recoveryRing;  // the control: its ring (mo.RING_NAMES), or the region of its button
		var opts = ring ? ringOptions() : null;  // its errors before Earth Engine
		var control = ring ? null : state.recoveryControl;
		if (control && control === state.region) throw new Error(t('recSame'));
		var steps = mo.seriesBins(s, c[0]);
		if (steps.length > LIMITS.maxSteps) throw new Error(fmt(t('tooManySteps'), steps.length, LIMITS.maxSteps));
		var names = ring ? mo.RING_NAMES : [state.regionName, control ? state.recoveryName : null];
		var name = title(e, [t('recovery').toLowerCase(), fmt(t('recEventIs'), c[1])]);
		var scale = mo.autoScale(mo.entryOf(s), state.info.area);
		var id = start();
		noteLand(id, state.stepMetric);
		var left = mo.partialSums(s, steps, state.stepMetric, true, null, c[0]);  // the incomplete totals, left out
		var isCommon = mo.checkCommon(state.commonPixels, state.stat, c[0]);
		function go(s, regions, label) {
			var common = null;
			if (isCommon) {  // against the reference years before the event (services.recovery_metrics)
				var wins = c[0] === '16-day' ? mo.windows(s.period, s.season) : [], partOf = {};
				var before = steps.filter(function (st) { return st[1] <= c[1]; }), first = mo.referenceStart(c[1], c[2], s.season);
				steps.forEach(function (st) { partOf[st[0]] = mo.anomalyPart(st[0], c[0], wins); });
				common = mo.commonOf(mo.withMetric(s, state.stepMetric), steps, c[0] === 'annual' ? before.slice(-c[2]) :
					before.filter(function (st) { return st[0] >= first; }), partOf, c[0]);
			}
			mo.series(s, regions, ring || control ? 2 : 1, state.stepMetric, state.stat, scale, state.info.crs, steps,
				function (error, rows) {
					if (id !== run) return;
					if (error) return fail(error);
					var of = {affected: [], control: []};
					rows = markedRows(s, rows, steps, left, true);  // without a value
					var parts = [];  // the steps left out for their coverage
					rows = seenRows(mo.withMetric(s, state.stepMetric), rows, steps, c[0], true, parts);
					rows.forEach(function (r) { (of[r.region] || []).push(r); });
					if (!of.affected.some(function (r) { return r.value !== null; })) return noData();
					function shown(warnings) {
						try {
							var found = mo.recoveryOf(of.affected, ring || control ? of.control : null, names, c[0], c[1], c[2],
								c[3], s.season, direction);
							// the reference years with data, or else the few that were asked for
							var short = mo.missingReference(found.metrics, c[2], parts, ['affected', 'control']) ||
								mo.shortReference(c[2], c[0], Boolean(ring || control));
							showRecovery(found, e, name, scale, c[1], c[0] === 'annual', mo.seasonOf(c[0], s.season), label, warnings.concat(short ?
								[ui.Label('⚠ ' + short, WARNING)] : []));
						} catch (err) {
							message(err.message || String(err), true);
						}
					}
					if (ring) return checkedRing(id, opts, rows, steps, state.stepMetric, scale, shown);
					shown([]);
				}, function (k, n) {
					if (id === run) message(fmt(t('progress'), k, n));
				}, null, true, state.info.area, common, {left: firstDays(left), least: state.minCoverage});
		}
		if (ring) return withRing(id, go);
		go(s, ee.FeatureCollection([ee.Feature(state.region.geometry(), {name: 'affected'})].concat(control ?
			[ee.Feature(control.geometry(), {name: 'control'})] : [])));
	}

	// The chart of the series S (_series of recovery.of_series) of the metrics M, with those of OTHER (the values of
	// the control) as a thin line: as charts.recovery_png, without the lines of the times (they are in the table);
	// ANNUAL, a single line of the area, the value of each year. The steps without data, filled by interpolation, are a thin
	// dashed line without points, never across the event, the day EV (charts._plot_measured). The step that holds the event
	// counts as after it, whatever its date (after, mo.firstAfter), and if that is before the event the whole lines break there
	function recoveryChart(m, other, label, e, name, annual, season, ev) {
		var s = m._series, ref = m.reference ? m.reference.interval : [null, null];
		var cols = [{id: 'date', label: t('date'), type: 'date'}], series = {};
		function level(v) { return s.dates.map(function () { return v; }); }
		function seen(q, j) { return !q.observed || q.observed[j]; }
		function measured(q, values) {  // null where there is no data: the line breaks there
			return values && values.map(function (v, j) { return seen(q, j) ? v : null; });
		}
		// those of the gaps, from the value before to the value after: a column, or two that take turns, so that a gap does not
		// go on to the next one over the value between them
		function filled(q, values) {
			var out = [], at = [];
			values.forEach(function (v, j) { if (seen(q, j)) at.push(j); });
			for (var i = 0; i + 1 < at.length; i++) {
				if (at[i + 1] === at[i] + 1 || (q.dates[at[i]] <= ev && ev <= q.dates[at[i + 1]]) ||
					(at[i] < q.after && q.after <= at[i + 1])) continue;
				var c = out.length && (out[0][at[i]] !== null || at[i] && out[0][at[i] - 1] !== null) ? 1 : 0;
				out[c] = out[c] || values.map(function () { return null; });
				for (var k = at[i]; k <= at[i + 1]; k++) out[c][k] = values[k];
			}
			return out;
		}
		var cut = s.after > 0 && s.after < s.dates.length && s.dates[s.after] < ev ? s.after : null;
		function lone(q, values) {  // the values without another one beside them, which a line does not show
			var out = values.map(function (v, j) {
				return seen(q, j) && !(j && j !== cut && seen(q, j - 1)) && !(j + 1 < values.length && j + 1 !== cut && seen(q, j + 1)) ? v : null;
			});
			return out.some(function (v) { return v !== null; }) ? out : null;
		}
		// ANNUAL: no seasonality to take out: the values are the only line of the area
		var lines = [[measured(s, s.values), label, annual ? {color: '#c0504d', lineWidth: 2, pointSize: 4} :
			{color: '#e3a9a6', lineWidth: 1}]].concat(annual ? [] : [
			[measured(s, s.deseasonalized), label + ', ' + t('recDeseasonalized'), {color: '#c0504d', lineWidth: 1.5}],
			[measured(s, s.trend), label + ', ' + t('recTrend'), {color: '#7f1d1d', lineWidth: 3}]], [
			[level(ref[0]), t('recReferenceLow'), {color: '#999999', lineWidth: 1, lineDashStyle: [6, 3]}],
			[level(ref[1]), t('recReferenceHigh'), {color: '#999999', lineWidth: 1, lineDashStyle: [6, 3]}]]);
		var at = {};
		if (other && other._series) {  // a control without values has no series
			measured(other._series, other._series.values).forEach(function (v, i) { at[other._series.dates[i]] = v; });
			lines.push([s.dates.map(function (d) { return at[d]; }), t('recControl'), {color: '#4f81bd', lineWidth: 1}]);
		}
		if (!m.direction) lines = [lines[0]];  // too short: the values alone
		var own = annual || !m.direction ? s.values : s.trend, legend = true;  // the line of the area, or its trend
		function gaps(q, values, color) {
			filled(q, values).forEach(function (v) {
				lines.push([v, t('recFilled'), {color: color, lineWidth: 1, lineDashStyle: [4, 3], pointSize: 0, visibleInLegend: legend}]);
				legend = false;  // once
			});
			var alone = annual ? null : lone(q, values);
			if (alone) lines.push([alone, label, {color: color, lineWidth: 0, pointSize: 4, visibleInLegend: false}]);
		}
		gaps(s, own, '#c0504d');
		if (other && other._series && m.direction) {
			var beside = {};
			other._series.dates.forEach(function (d, i) { beside[d] = i; });
			var same = s.dates.map(function (d) { return beside[d]; });
			gaps({dates: s.dates, after: s.after, observed: same.map(function (i) { return i !== undefined && seen(other._series, i); })},
				same.map(function (i) { return i === undefined ? null : other._series.values[i]; }), '#4f81bd');
		}
		lines.forEach(function (l, i) {
			cols.push({id: 'c' + i, label: l[1], type: 'number'});
			series[i] = l[2];
		});
		var data = s.dates.map(function (d, j) {
			return {c: [stepCell(d, season)].concat(lines.map(function (l) {
				var v = l[0] ? l[0][j] : null;
				return {v: typeof v === 'number' && isFinite(v) ? v : null};
			}))};
		});
		var hAxis = dateAxis(s.dates, data, season, annual);  // a series too short may have a single value
		if (cut !== null) {  // a row without values breaks the lines there, but not those of the reference
			data.splice(cut, 0, {c: [stepCell(s.dates[cut], season)].concat(lines.map(function (l) {
				return {v: l[1] === t('recReferenceLow') || l[1] === t('recReferenceHigh') ? data[cut].c[lines.indexOf(l) + 1].v : null};
			}))});
		}
		return ui.Chart({cols: cols, rows: data}, 'LineChart', {title: name, series: series, hAxis: hAxis,
			pointSize: hAxis.viewWindow ? 6 : 0,
			vAxis: {title: label === t('recDifference') ? t('recDifference') : axisTitle(e, state.stepMetric, state.stat)},
			legend: {position: 'bottom'}});
	}

	// The table (the main columns of services.RECOVERY_COLUMNS, all of them in the CSV), the notes, the charts of the
	// affected area and of the difference affected - control (ANNUAL: of a value per year; SEASON: see dateAxis), and the references of the
	// method; RING, the label of the
	// control ring; WARNINGS, the labels of those of the ring and of the reference
	function showRecovery(r, e, name, scale, ev, annual, season, ring, warnings) {
		var shown = ['direction', 'n_reference', 'S95', 'minimum_effect', 'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years',
			'RET_years', 'recovered_pct'];
		var label = {affected: t('recAffected'), control: t('recControl'), difference: t('recDifference')};
		var table = [[t('recSeries'), t('region')].concat(shown)].concat(r.rows.map(function (x) {
			return [label[x.series], x.region].concat(shown.map(function (k) {
				return x[k] === null ? '' : typeof x[k] === 'number' ? num(x[k], 4) : x[k];
			}));
		}));
		var notes = [];
		Object.keys(r.metrics).forEach(function (k) {
			if (r.metrics[k].notes.length) notes.push(label[k] + ': ' + r.metrics[k].notes.join('; '));
		});
		if (r.pre_fit_warning) notes.push('⚠ ' + r.pre_fit_warning);  // the control did not follow the affected area
		if (r.gaps_warning) notes.push('⚠ ' + r.gaps_warning);  // the gaps of both areas differ
		if (r.control_change_warning) notes.push('⚠ ' + r.control_change_warning);  // the control changed too
		var fit = r.pre_fit, tr = fit && fit.trend || {};
		function n3(x) { return x === null || x === undefined ? '–' : num(x, 3); }
		var fitLabel = fit ? [ui.Label(fmt(t('recPreFit'), r.rows[0].region + ' | ' + r.rows[1].region, n3(fit.r),
			n3(fit.difference_sd), n3(tr.sen_per_year), n3(tr.p_value)), SMALL)] : [];
		var m = r.metrics, charts = [recoveryChart(m.affected, m.control, label.affected, e, name, annual, season, ev)];
		if (m.difference && m.difference._series) {
			charts.push(recoveryChart(m.difference, null, label.difference, e, label.difference + ' · ' +
				fmt(t('recEventIs'), ev), annual, season, ev));
		}
		show([ui.Label(name, {fontWeight: 'bold'}), ui.Chart(table, 'Table')].concat(ring ? [ring] : [], warnings || [], fitLabel, notes.map(function (n) { return ui.Label(n, WARNING); }), charts, [
			ui.Label(t('recMethod'), SMALL), ui.Label(fmt(t('scaleNote'), num(scale)) + ' ' + t('chartHelp'), SMALL),
			csvWidget(r.rows, mo.RECOVERY_COLUMNS, name, e)]));
	}

	// Burn severity -------------------------------------------------------------------------------------------------

	// The NBR of the index REF of a fire in PERIOD (that before or after it): the metric of its images chosen (the
	// median by default) in the season chosen of each year, with the pixel filters of the fires and the conditions of
	// where over the period before the fire, as services.burn_severity
	function fireSpec(ref, period) {
		var season = null;
		if (state.fireSeasonOn) {
			state.fireSeason.forEach(function (d) { if (!mo.isMonthDay(d)) throw new Error(fmt(t('badDate'), d)); });
			season = state.fireSeason.slice();
		}
		var q = mo.burnQuality(qualityFor(ref));
		delete q.view_zenith;  // that of the variable of the panel: the RdNBR of MODIS takes the default (40°), as QGIS
		var s = mo.spec({ref: ref, period: period.slice(), season: season, metric: state.fireMetric,
			quality: q, where: whereArgs(state.fireBefore)});
		mo.windows(s.period, s.season);
		return s;
	}

	// RBR: a continuous map of red (burned) to green (regrowth), its statistics over each region and its GeoTIFF
	function burnRatio(offset) {
		var ref = state.fireSensor === 'Landsat' ? 104 : 103;
		var e = mo.byRef(ref);
		if (!ready(e)) return;
		checkPeriod(state.fireBefore);
		checkPeriod(state.fireAfter);
		var before = fireSpec(ref, state.fireBefore);
		var after = fireSpec(ref, state.fireAfter);
		var scale = Number(e.m);
		if (offset === undefined) return withOffset(before, after, scale, burnRatio);
		mo.used(before);
		mo.used(after);
		var out = mo.burnRatio(before, after, state.region, scale, state.info.crs, offset);
		var name = title(e, ['RBR', before.period.join('/') + ' → ' + after.period.join('/')], null,
			state.fireSeasonOn ? state.fireSeason : null);
		var vis = {min: -0.5, max: 0.5, palette: mo.DIVERGING.slice().reverse()};
		map.addLayer(out.image.select('rbr'), vis, name);
		colourBar(vis, name);
		var id = start();
		out.stats.evaluate(guardedAsync(id, function (fc) {
			var rows = mo.rbrTable(fc.features);
			mo.withNotes(runNotes, function () { mo.burnNoDataWarning(before, rows); });
			var stats = ['mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max'];
			var table = [[t('region')].concat(stats.map(metricName), [t('hectares'), t('withoutData')])].concat(rows.map(function (r) {
				return [r.region].concat(stats.map(function (k) { return r[k] === null ? '' : num(r[k], 3); }),
					[num(r.ha, 4), noDataCell(r)]);
			}));
			show([ui.Label(name, {fontWeight: 'bold'})].concat(offsetLabel(offset), [ui.Label(t('rbrNote'), SMALL),
				ui.Chart(table, 'Table'),
				ui.Label(fmt(t('scaleNote'), num(scale)), SMALL), csvWidget(rows, mo.RBR_COLUMNS, name),
				downloadWidget(out.image, e, ['rbr', 'dnbr', 'nbr_before', 'nbr_after'], name),
				perimeterWidget(out.image.select('rbr'), 'RBR', scale, e, name, before, after)]));
		}));
	}

	// The hectares without data of R (a row of mo.burnNoData or of the statistics) and their percentage of the region: «842.1 (37 %)»
	function noDataCell(r) {
		var ha = r.total === undefined ? r.no_data_ha : r.ha, percent = r.total === undefined ? r.no_data_percent : r.percent;
		if (!ha) return '0';
		return num(ha, 4) + ' (' + (percent < 0.1 ? '< ' + num(0.1) : percent < 100 && percent >= 99.5 ? '> 99' : num(percent, percent < 9.95 ? 2 : 3)) + ' %)';
	}

	// The rows of a table of classes for the hectares without data of each region of ROWS, after those of its classes
	function noDataRows(rows, many) {
		return mo.burnNoData(rows).map(function (r) { return [(many ? r.region + ': ' : '') + t('withoutData'), '', noDataCell(r)]; });
	}

	// services._offset: with an offset region (state.offsetRegion), its offset (mo.burnOffset), then THEN(offset), or
	// the error of the package if it has no pixel with a dNBR; without one, THEN(null)
	function withOffset(before, after, scale, then) {
		if (!state.offsetRegion) return then(null);
		var id = start();
		ee.Number(mo.burnOffset(before, after, state.offsetRegion, scale, state.info.crs))
			.evaluate(guardedAsync(id, function (v) {
				if (v === null || v === undefined) return message(mo.OFFSET_NONE, true);
				then(v);
			}));
	}

	// the offset of the dNBR subtracted (the answer key offset of the package), if any, to show with the results
	function offsetLabel(offset) {
		return offset === null || offset === undefined ? [] : [ui.Label(fmt(t('offsetValue'), num(offset, 4)))];
	}

	// The perimeter of the burned area (services.burn_severity with perimeter: mo.burnPerimeter) of the burn index
	// INDEX, whose image is VALUE, of pixels of SCALE m: the value from which a pixel is burned (empty: that of its
	// classes; the RBR has none) and the smallest patch and island (ha); its polygons on the map, their hectares, their
	// download (GeoJSON or KML, with the fields of the file of the package) and the button to make them the region of
	// the next analyses. E: the entry; NAME: the name of the result; BEFORE and AFTER: the specs of the periods
	function perimeterWidget(value, index, scale, e, name, before, after) {
		var panel = ui.Panel();
		var out = ui.Panel();
		var region = state.region, info = state.info, regionName = state.regionName;  // those of the severity, whatever is chosen later
		var classes = mo.CLASSES[index];
		// the value of the classes as fire.CLASSES writes it (dNBR 0.1, not 0.1000), with the decimal comma in Spanish
		var hint = classes ? String(classes.burned).replace('.', state.lang === 'es' ? ',' : '.') : '';
		var low = ui.Textbox({placeholder: classes ? index + ' ' + hint : 'RBR', style: {width: '80px'}});
		var smallest = ui.Textbox({value: num(mo.PERIMETER_MIN_HA), style: {width: '50px'}});
		// the patches kept (fire.check_keep): all, the largest (largest) or the one nearest to a point (seed)
		var keepSelect = select(['all', 'largest', 'nearest'].map(function (k) {
			return {value: k, label: t('keep_' + k)};
		}), 'all', function () {}, '150px');
		var point = ui.Textbox({placeholder: '-3.42, 37.01', style: {width: '100px'}});
		panel.add(ui.Label(t('perimeter'), {fontWeight: 'bold', fontSize: '12px', margin: '10px 8px 0 8px'}));
		panel.add(ui.Label(t('perimeterHelp'), SMALL));
		panel.add(row(ui.Label(t('burnedFrom'), SMALL), low, ui.Label(t('smallest'), SMALL), smallest,
			ui.Label('ha', SMALL)));
		panel.add(row(ui.Label(t('keep'), SMALL), keepSelect, point));
		panel.add(button(t('perimeterButton'), function () {
			out.clear();
			var threshold, minHa, keep;
			try {
				var given = String(low.getValue() || '').trim().replace(',', '.');
				threshold = mo.burnedMin(index, given === '' ? null : given);
				minHa = Number(String(smallest.getValue() || '').trim().replace(',', '.') || mo.PERIMETER_MIN_HA);
				if (isNaN(threshold) || isNaN(minHa) || minHa < 0) throw new Error(t('perimeterNumbers'));
			} catch (err) {
				return out.add(ui.Label(err.message || String(err), {color: '#b00020'}));
			}
			try {
				var mode = keepSelect.getValue();
				var parts = String(point.getValue() || '').trim().split(/\s*[,;]\s*|\s+/);
				keep = mo.checkKeep(mode === 'nearest' ? parts : null, mode === 'largest');
			} catch (err) {
				return out.add(ui.Label(t('keepPoint'), {color: '#b00020'}));
			}
			out.add(ui.Label(t('computing'), SMALL));
			mo.burnPerimeter(value, threshold, region, scale, info.crs, minHa, keep).evaluate(function (fc,
				error) {
				out.clear();
				if (error) return out.add(ui.Label(t('error') + error, {color: '#b00020'}));
				var found = fc.features.filter(function (f) { return f.properties.ha > 0; });
				if (!found.length) return out.add(ui.Label(fmt(t('noBurned'), index, num(threshold)), SMALL));
				// the polygons as they came, without computing them again in each use (fire.PERIMETER_FIELDS)
				var polygons = ee.FeatureCollection(found.map(function (f) {
					var p = f.properties;
					return ee.Feature(ee.Geometry(f.geometry, null, false), {name: t('burnedArea') + ' · ' + p.name,
						region: String(p.name), ha: p.ha, patches: p.patches, index: index, burned_min: threshold,
						min_ha: minHa, sensor: e.sensor, before: before.period.join('/'), after: after.period.join('/')});
				}));
				outline(map.addLayer(polygons.style({color: '000000', fillColor: '00000000', width: 2}), {},
					name + ' · ' + t('perimeterLayer')));
				found.forEach(function (f) {
					out.add(ui.Label((found.length > 1 ? f.properties.name + ': ' : '') +
						fmt(t('perimeterHa'), num(f.properties.ha, 5), f.properties.patches), {fontSize: '12px'}));
				});
				if (keep) {  // perimeter_kept of the package
					out.add(ui.Label(fmt(t('perimeterKept'), keep === 'largest' ? t('keptLargest') :
						fmt(t('keptNearest'), String(keep[0]), String(keep[1]))), SMALL));
				}
				// with .geo: without it, Earth Engine writes the GeoJSON without the polygons (the KML has them anyway)
				var fields = ['region', 'ha', 'patches', 'index', 'burned_min', 'min_ha', 'sensor', 'before', 'after',
					'.geo'];
				var links = ui.Panel([], ui.Panel.Layout.flow('horizontal'));
				out.add(links);
				[['geojson', 'geojson'], ['kml', 'kml']].forEach(function (k) {
					polygons.getDownloadURL(k[0], fields, fileName(name, e, '_perimeter'), function (url, err) {
						if (url) links.add(ui.Label(t(k[1]) + ' ↓', {fontSize: '12px'}, url));
						else if (err) links.add(ui.Label(t('error') + err, {color: '#b00020', fontSize: '12px'}));
					});
				});
				out.add(button(t('useRegion'), function () {
					// in the parameters, the polygons as GeoJSON (the package names each by its name, areas.region)
					setRegion(polygons, t('burnedArea') + ' · ' + regionName, {geojson: {type: 'FeatureCollection',
						features: found.map(function (f) {
							return {type: 'Feature', geometry: f.geometry,
								properties: {name: t('burnedArea') + ' · ' + f.properties.name}};
						})}});
				}));
			});
		}));
		panel.add(out);
		return panel;
	}

	// The references of the RdNBR shown with its results, as catalog.json cites them (methods.rdnbr: miller2007 and
	// howe2022; with MODIS also veraverbeke2010, the NBR of its bands 2 and 7): [citation, DOI, only with MODIS]
	var RDNBR_REFERENCES = [
		['Miller, J. D., & Thode, A. E. (2007). Quantifying burn severity in a heterogeneous landscape with a relative ' +
			'version of the delta Normalized Burn Ratio (dNBR). Remote Sensing of Environment, 109(1), 66–80.',
			'10.1016/j.rse.2006.12.006', false],
		['Howe, A. A., Parks, S. A., Harvey, B. J., Saberi, S. J., Lutz, J. A., & Yocom, L. L. (2022). Comparing ' +
			'Sentinel-2 and Landsat 8 for burn severity mapping in Western North America. Remote Sensing, 14(20), 5249.',
			'10.3390/rs14205249', false],
		['Veraverbeke, S., Lhermitte, S., Verstraeten, W. W., & Goossens, R. (2010). The temporal dimension of ' +
			'differenced Normalized Burn Ratio (dNBR) fire/burn severity studies: The case of the large 2007 Peloponnese ' +
			'wildfires in Greece. Remote Sensing of Environment, 114(11), 2548–2563.', '10.1016/j.rse.2010.05.029', true],
		['Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global surface ' +
			'water and its long-term changes. Nature, 540(7633), 418–422. Source: EC JRC/Google.', '10.1038/nature20584',
			false]
	];

	// The entry of the catalog of the burn severity chosen (mo.burnEntry): that of its index and of its sensor or, for
	// MODIS (only the RdNBR), of its collection, Terra or Aqua
	function fireEntry() {
		var modis = mo.RDNBR_MODIS.indexOf(state.fireSensor) >= 0;
		return mo.burnEntry(state.fireIndex, modis ? 'Modis' : state.fireSensor, modis ? state.fireSensor : null);
	}

	// RdNBR (Miller & Thode 2007): its classes on the map, with their legend, and the continuous RdNBR under them (from
	// red, burned, to green, regrowth: shown from the list of layers); the hectares of each class and the changed area
	// of each region, the statistics of the RdNBR, its references, the CSV of the classes and the GeoTIFF
	function burnRelative(offset) {
		var e = fireEntry();
		if (!ready(e)) return;
		checkPeriod(state.fireBefore);
		checkPeriod(state.fireAfter);
		var before = fireSpec(e.ref, state.fireBefore);
		var after = fireSpec(e.ref, state.fireAfter);
		var scale = Number(e.m);
		if (offset === undefined) return withOffset(before, after, scale, burnRelative);
		mo.used(before);
		mo.used(after);
		var modis = e.sensor === 'Modis';
		var out = mo.burnSeverity(before, after, state.region, scale, state.info.crs, 'RdNBR', offset);
		var periods = before.period.join('/') + ' → ' + after.period.join('/');
		var name = title(e, modis ? [e.col.split('/').pop(), periods] : [periods], null,
			state.fireSeasonOn ? state.fireSeason : null);  // MOD09GA (Terra), MYD09GA (Aqua)
		var vis = {min: mo.RDNBR_RANGE[0], max: mo.RDNBR_RANGE[1], palette: mo.DIVERGING.slice().reverse()};
		map.addLayer(out.image.select('rdnbr'), vis, name, false);
		map.addLayer(out.image.select('severity'), {min: 0, max: 3, palette: mo.RDNBR_COLOURS},
			name + ' · ' + t('severityClasses'));
		classLegend(t('rdnbrLegend'), mo.severityLegend('RdNBR', state.lang).map(function (c) {
			return mo.classLabel(c, state.lang);
		}), mo.RDNBR_COLOURS);
		addColourBar(vis, t('rdnbrBar'), '8px 0 4px 0');
		var id = start();
		// one evaluate for each collection: in an ee.Dictionary, a FeatureCollection comes back without its features
		out.hectares.evaluate(guardedAsync(id, function (hectares) { out.stats.evaluate(guardedAsync(id, function (st) {
			var d = {hectares: hectares, stats: st};
			var rows = [];
			d.hectares.features.forEach(function (f) {
				rows = rows.concat(mo.severityTable(f.properties.groups, String(f.properties.name), state.lang, 'RdNBR'));
			});
			mo.withNotes(runNotes, function () { mo.burnNoDataWarning(before, rows); });
			var changed = mo.burnedHa(rows);
			var regions = regionsOf(rows);
			var areas = regions.length > 1 ? regions.map(function (r) {
				return ui.Label(r + ': ' + fmt(t('changed'), num(changed[r], 4)));
			}) : [ui.Label(fmt(t('changed'), num(changed[regions[0]] || 0, 4)))];
			function limit(x) {  // the limits of the classes as fire.class_label writes them: 0.069, not 0.06900
				var s = String(Number(Number(x).toPrecision(4)));
				return state.lang === 'es' ? s.replace('.', ',') : s;
			}
			var table = [[t('klass'), 'RdNBR', t('hectares')]].concat(rows.map(function (r) {
				var range = (r.rdnbr_min === null ? '< ' + limit(r.rdnbr_max) : r.rdnbr_max === null ?
					'≥ ' + limit(r.rdnbr_min) : limit(r.rdnbr_min) + ' – ' + limit(r.rdnbr_max));
				return [(regions.length > 1 ? r.region + ': ' : '') + r.label, range, num(r.ha, 4)];
			}), noDataRows(rows, regions.length > 1));
			var stats = ['mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max'];
			var statsRows = mo.rdnbrTable(d.stats.features);
			var statsTable = [[t('region')].concat(stats.map(metricName), [t('hectares'), t('withoutData')])].concat(statsRows.map(
				function (r) {
					return [r.region].concat(stats.map(function (k) {
						return r[k] === null || r[k] === undefined ? '' : num(r[k], 3);
					}), [num(r.ha, 4), noDataCell(r)]);
				}));
			var refs = [ui.Label(t('references'), {fontSize: '12px', fontWeight: 'bold'})].concat(
				RDNBR_REFERENCES.filter(function (r) { return modis || !r[2]; }).map(function (r) {
					return ui.Label(r[0] + ' https://doi.org/' + r[1], SMALL, 'https://doi.org/' + r[1]);
				}));
			show([ui.Label(name, {fontWeight: 'bold'})].concat(areas, offsetLabel(offset), [ui.Chart(table, 'Table'),
				ui.Chart(statsTable, 'Table'), ui.Label(t('rdnbrNote'), SMALL)], modis ? [ui.Label(t('modisNote'), SMALL)] :
				[], refs, [ui.Label(fmt(t('scaleNote'), num(scale)), SMALL), csvWidget(rows, mo.RDNBR_COLUMNS, name),
				downloadWidget(out.image, e, ['rdnbr', 'severity', 'dnbr', 'nbr_before', 'nbr_after'], name),
				perimeterWidget(out.image.select('rdnbr'), 'RdNBR', scale, e, name, before, after)]));
		})); }));
	}

	function burn(offset) {
		computed('burn_severity');
		if (state.fireIndex === 'RBR') return burnRatio(offset);
		if (state.fireIndex === 'RdNBR') return burnRelative(offset);
		var ref = state.fireSensor === 'Landsat' ? 101 : 102;
		var e = mo.byRef(ref);
		if (!ready(e)) return;
		checkPeriod(state.fireBefore);
		checkPeriod(state.fireAfter);
		var before = fireSpec(ref, state.fireBefore);
		var after = fireSpec(ref, state.fireAfter);
		var scale = Number(e.m);
		if (offset === undefined) return withOffset(before, after, scale, burn);
		mo.used(before);
		mo.used(after);
		var out = mo.burnSeverity(before, after, state.region, scale, state.info.crs, 'dNBR', offset);
		var names = mo.SEVERITY.map(function (c) { return state.lang === 'en' ? c[3] : c[2]; });
		var name = title(e, [t('dnbr'), before.period.join('/') + ' → ' + after.period.join('/')], null,
			state.fireSeasonOn ? state.fireSeason : null);
		map.addLayer(out.image.select('severity'), {min: -2, max: 4, palette: mo.SEVERITY_COLOURS}, name);
		classLegend(t('dnbrLegend'), names, mo.SEVERITY_COLOURS);
		var id = start();
		out.hectares.evaluate(guardedAsync(id, function (fc) {
			var rows = [];
			fc.features.forEach(function (f) {
				rows = rows.concat(mo.severityTable(f.properties.groups, String(f.properties.name), state.lang));
			});
			mo.withNotes(runNotes, function () { mo.burnNoDataWarning(before, rows); });
			var burned = rows.filter(function (r) { return r['class'] >= 1; }).reduce(function (a, r) { return a + r.ha; }, 0);
			var regions = regionsOf(rows);
			var table = [[t('klass'), t('dnbr'), t('hectares')]].concat(rows.map(function (r) {
				var range = (r.dnbr_min === null ? '< ' + num(r.dnbr_max) : r.dnbr_max === null ? '≥ ' + num(r.dnbr_min) :
					num(r.dnbr_min) + ' – ' + num(r.dnbr_max));
				return [(regions.length > 1 ? r.region + ': ' : '') + r.label, range, num(r.ha, 4)];
			}), noDataRows(rows, regions.length > 1));
			show([ui.Label(name, {fontWeight: 'bold'})].concat(offsetLabel(offset), [ui.Label(fmt(t('burned'),
				num(burned, 4))), ui.Chart(table, 'Table'), ui.Label(fmt(t('scaleNote'), num(scale)), SMALL),
				csvWidget(rows, mo.BURN_COLUMNS, name),
				downloadWidget(out.image, e, ['dnbr', 'severity', 'nbr_before', 'nbr_after'], name),
				perimeterWidget(out.image.select('dnbr'), 'dNBR', scale, e, name, before, after)]));
		}));
	}

	// The burn severity: first the index, as its sensors depend on it (mo.BURN_SENSORS: MODIS Terra and Aqua only for
	// the RdNBR), then the sensor and the periods before and after the fire
	function fireWidgets() {
		var w = [];
		var rdnbr = state.fireIndex === 'RdNBR';
		var modis = mo.RDNBR_MODIS.indexOf(state.fireSensor) >= 0;
		w.push(row(ui.Label(t('index')), select(mo.BURN_INDICES.map(function (i) {
			return {value: i, label: t('idx_' + i)};
		}), state.fireIndex, function (v) {
			state.fireIndex = v;
			// MODIS only with the RdNBR: Landsat, as big regions
			if (v !== 'RdNBR' && mo.RDNBR_MODIS.indexOf(state.fireSensor) >= 0) state.fireSensor = 'Landsat';
			render();
		}, '260px')));
		var sensors = [{value: 'Sentinel-2', label: 'Sentinel-2 (20 m)'}, {value: 'Landsat', label: 'Landsat (30 m)'}];
		if (rdnbr) {
			sensors = sensors.concat([{value: mo.RDNBR_MODIS[0], label: 'MODIS Terra (500 m)'},
				{value: mo.RDNBR_MODIS[1], label: 'MODIS Aqua (500 m)'}]);
		}
		w.push(row(ui.Label(t('sensor')), select(sensors, state.fireSensor, function (v) {
			state.fireSensor = v;
			if (rdnbr) render();  // the note of MODIS
		})));
		if (rdnbr) w.push(ui.Label(t('rdnbrHint'), SMALL));
		if (rdnbr && modis) w.push(ui.Label(t('modisNote'), SMALL));
		w.push(ui.Label(t('before'), {margin: '4px 8px 0 8px'}));
		w.push(row(box(state.fireBefore[0], function (v) { state.fireBefore[0] = v.trim(); }), ui.Label(t('to')),
			box(state.fireBefore[1], function (v) { state.fireBefore[1] = v.trim(); })));
		w.push(ui.Label(t('after'), {margin: '4px 8px 0 8px'}));
		w.push(row(box(state.fireAfter[0], function (v) { state.fireAfter[0] = v.trim(); }), ui.Label(t('to')),
			box(state.fireAfter[1], function (v) { state.fireAfter[1] = v.trim(); })));
		// the metric of the images of each period (the median by default) and the season of each year of both
		w.push(row(ui.Label(t('fireMetric')), select(FIRE_METRICS.map(function (m) {
			return {value: m, label: metricName(m)};
		}), state.fireMetric, function (v) { state.fireMetric = v; })));
		w.push(check(t('fireSeason'), state.fireSeasonOn, function (v) {
			state.fireSeasonOn = v;
			render();
		}));
		if (state.fireSeasonOn) {
			w.push(row(box(state.fireSeason[0], function (v) { state.fireSeason[0] = v.trim(); }, '70px'), ui.Label(t('to')),
				box(state.fireSeason[1], function (v) { state.fireSeason[1] = v.trim(); }, '70px')));
		}
		// the offset region (offset_region): the region chosen when its button is pressed
		w.push(ui.Label(state.offsetRegion ? fmt(t('offsetIs'), state.offsetName) : t('offsetNone'), SMALL));
		var use = button(t('offsetUse'), function () {
			if (regionWaits()) return;
			if (!state.region) return message(t('noRegion'), true);
			state.offsetRegion = state.region;
			state.offsetName = state.regionName;
			state.offsetSpec = state.regionSpec ? copyOf(state.regionSpec) : null;
			render();
		});
		w.push(state.offsetRegion ? row(use, button(t('offsetClear'), function () {
			state.offsetRegion = state.offsetName = state.offsetSpec = null;
			render();
		})) : use);
		w.push(button(t('burn'), guarded(burn)));
		return w;
	}

	// Parameters of the analysis as JSON (monitoreo.parameters) ----------------------------------------------------

	// The analyses of the app as the functions of monitoreo.services that compute the same (parameters.ANALYSES): the
	// group of the panel and the button that compute each one, the parameters it takes, with the names of the services
	// (the other parameters of the services are not options of the app), and the values of those not given (the
	// defaults of the arguments of the services)
	var SOURCE = ['variable', 'sensor', 'collection', 'ref', 'image', 'band', 'band_reducer', 'band_scale', 'band_offset',
		'unit'];
	var PIXELS = ['start', 'end', 'season', 'quality', 'where'];
	var MAP_OPTIONS = ['metric', 'temporal', 'interannual'];
	var MAP_DEFAULTS = {metric: 'median', temporal: 'period', interannual: 'mean'};
	var RANGE = ['percentiles', 'vmin', 'vmax'];  // the colour range (maps.vis_params), the same in the services
	var ANALYSES = {
		map_layer: {group: 'map', button: 'addMap', takes: ['region'].concat(SOURCE, PIXELS, MAP_OPTIONS, RANGE),
			defaults: MAP_DEFAULTS},
		rgb_map: {group: 'map', button: 'addMap', takes: ['region'].concat(SOURCE, PIXELS, MAP_OPTIONS, RANGE),
			defaults: MAP_DEFAULTS},
		compare_map: {group: 'map', button: 'addMap',
			takes: ['region', 'other_start', 'other_end'].concat(SOURCE, PIXELS, MAP_OPTIONS, RANGE, ['z', 'fdr']),
			defaults: MAP_DEFAULTS},
		area_by_class: {group: 'areas', button: 'computeAreas',
			takes: ['region', 'landcover', 'year', 'other_year', 'breaks', 'trend', 'step', 'part', 'alpha', 'test',
				'min_years', 'fdr'].concat(
				SOURCE, PIXELS, MAP_OPTIONS),
			defaults: {temporal: 'period', interannual: 'mean', step: 'annual', alpha: 0.05, test: 'mk'}},
		region_stats: {group: 'gradients', button: 'zoneOrRegion', takes: ['region', 'zones'].concat(SOURCE, PIXELS,
			MAP_OPTIONS), defaults: MAP_DEFAULTS},
		transect: {group: 'gradients', button: 'drawLine', takes: ['line'].concat(SOURCE, PIXELS, MAP_OPTIONS),
			defaults: MAP_DEFAULTS},
		timelapse: {group: 'animation', button: 'makeAnimation',
			takes: ['region', 'step', 'metric'].concat(SOURCE, PIXELS, RANGE, ['same_colours']),
			defaults: {step: 'annual', metric: 'median'}},
		time_series: {group: 'series', button: 'computeSeries',
			takes: ['region', 'step', 'metric', 'stat', 'doy', 'interannual', 'other_variable', 'other_sensor',
				'other_collection', 'min_coverage', 'ring', 'tide'].concat(SOURCE, PIXELS), defaults: {step: 'monthly', metric: 'mean', stat: 'mean'}},
		compare_series: {group: 'series', button: 'computeSeries',
			takes: ['region', 'other_start', 'other_end', 'step', 'metric', 'stat', 'min_coverage', 'common_pixels'].concat(SOURCE,
				PIXELS),
			defaults: {step: 'monthly', metric: 'mean', stat: 'mean'}},
		image_count: {group: 'series', button: 'countImages', takes: ['region', 'step'].concat(SOURCE, PIXELS),
			defaults: {step: 'annual'}},
		recovery_metrics: {group: 'recovery', button: 'computeRecovery',
			// (affected, control and pairs: applied as not, with the reason: recControlApply)
			takes: ['region', 'event', 'step', 'metric', 'stat', 'reference_years', 'equilibrium', 'direction', 'ring',
				'min_coverage', 'common_pixels', 'affected', 'control', 'pairs'].concat(SOURCE, PIXELS),
			defaults: {step: 'monthly', metric: 'mean', stat: 'mean', reference_years: 3, equilibrium: 0.05}},
		anomalies: {group: 'series', button: 'computeAnomalies',
			takes: ['region', 'step', 'metric', 'stat', 'reference', 'threshold', 'min_years', 'min_coverage',
				'common_pixels'].concat(SOURCE, PIXELS),  // (min_years other than 3: applied as not)
			defaults: {step: 'monthly', metric: 'mean', stat: 'mean', threshold: 1.5}},
		trend_table: {group: 'trends', button: 'trendTable',
			takes: ['region', 'step', 'metric', 'stat', 'alpha', 'test', 'deseasonalize', 'min_coverage',
				'common_pixels', 'zones', 'tide'].concat(SOURCE, PIXELS),
			defaults: {step: 'annual', metric: 'mean', stat: 'mean', alpha: 0.05, test: 'mk'}},
		trend_map: {group: 'trends', button: 'trendMap',
			takes: ['region', 'step', 'part', 'output', 'metric', 'alpha', 'test', 'fdr', 'deseasonalize', 'min_years'].concat(SOURCE,
				PIXELS, RANGE),
			defaults: {step: 'annual', output: 'slope', metric: 'mean', test: 'mk'}},
		breaks_map: {group: 'changes', button: 'changeMap',
			takes: ['region', 'metric', 'direction', 'sort', 'min_magnitude', 'max_duration', 'change_years', 'max_segments',
				'recovery_threshold', 'pval_threshold'].concat(SOURCE, PIXELS),
			defaults: {metric: 'median', direction: 'decrease', sort: 'greatest'}},
		burn_severity: {group: 'fire', button: 'burn',
			takes: ['region', 'sensor', 'collection', 'start', 'end', 'other_start', 'other_end', 'index', 'metric',
				'season', 'quality', 'where', 'perimeter', 'burned_min', 'min_ha', 'offset_region', 'seed', 'largest'],
			defaults: {sensor: 'Sentinel-2', index: 'dNBR', metric: 'median'}}
	};
	// the analyses of the services that the app computes as another one: the files of its maps and series
	var ALIASES = {map_figure: 'map_layer', download_image: 'map_layer', export_image: 'map_layer',
		download_rgb: 'rgb_map', download_comparison: 'compare_map', download_trend: 'trend_map',
		time_series_to_drive: 'time_series'};
	// the order of the parameters written, as that of the arguments of the services
	var PARAMETER_ORDER = ['region', 'line', 'variable', 'sensor', 'collection', 'ref', 'image', 'band', 'band_reducer',
		'band_scale', 'band_offset', 'unit', 'start', 'end', 'other_start', 'other_end', 'landcover', 'year', 'other_year',
		'breaks', 'trend', 'zones', 'index', 'step', 'part', 'output', 'metric', 'temporal', 'interannual', 'stat',
		'reference', 'threshold', 'event', 'reference_years', 'equilibrium', 'direction', 'sort', 'min_magnitude', 'max_duration', 'change_years',
		'max_segments', 'recovery_threshold', 'pval_threshold', 'alpha', 'fdr',
		'test', 'deseasonalize', 'min_years', 'doy', 'other_variable', 'other_sensor', 'other_collection', 'season', 'quality', 'where', 'vmin', 'vmax', 'percentiles',
		'z', 'same_colours', 'min_coverage', 'common_pixels', 'ring'];
	// areas.REGION_KEYS: the kinds of region of the services; the app takes some of them (applyRegion)
	var REGION_KEYS = ['geojson', 'file', 'wdpa_id', 'wdpa_name', 'ecoregion_id', 'ecoregion_at', 'biome_id', 'biome_at',
		'country', 'admin1', 'admin2', 'admin3', 'island_at', 'sea', 'sea_at', 'bbox', 'boxes', 'point', 'ems', 'effis_id', 'wfs',
		'url', 'basin_id', 'basin_at'];
	// the official perimeters of areas.region (monitoreo.perimeters), downloaded from the web: not in the app
	var PERIMETER_KEYS = ['ems', 'effis_id', 'wfs', 'url'];

	var analysisSelect = null;  // the select of the analysis whose parameters are shown
	var paramsBox = null, paramsSaid = null;  // the box of the parameters (JSON) and what Show said, when shown

	// NAME (a function of the services) is the analysis of the parameters: the one computed last
	function computed(name) {
		state.analysis = name;
		if (analysisSelect) analysisSelect.setValue(name, false);
		// parameters shown before: those of this computation now, not of the one before (copied by mistake)
		// (only if the box still has what Show wrote: not a JSON pasted there to apply)
		if (state.paramsReport && state.paramsReport.shown && state.paramsText === state.paramsReport.text) {
			state.paramsReport = parametersReport(name);
			state.paramsReport.updated = true;
			if (paramsBox) paramsBox.setValue(state.paramsText, false);
			if (paramsSaid) {  // without drawing the whole panel again during the computation
				paramsSaid.clear();
				reportWidgets().forEach(function (x) { paramsSaid.add(x); });
			}
		}
	}

	function copyOf(x) {
		return JSON.parse(JSON.stringify(x));
	}

	function ordered(p) {
		var out = {};
		PARAMETER_ORDER.forEach(function (k) { if (p[k] !== undefined) out[k] = p[k]; });
		Object.keys(p).forEach(function (k) { if (!out.hasOwnProperty(k)) out[k] = p[k]; });
		return out;
	}

	// The variable of the catalog of the entry E as the services name it: its variable and sensor and, when they do not
	// find it (catalog.find takes the first entry that has them), its collection, and else its ref
	function variableParameters(e) {
		var p = {variable: e.index, sensor: e.sensor};
		if (mo.findEntry(e.index, e.sensor) !== e) p.collection = e.col;
		if (mo.findEntry(e.index, e.sensor, p.collection) !== e) p.ref = e.ref;
		return p;
	}

	// The data of Earth Engine of the entry E (dataEntry) as the services take them: their ID as a collection (images
	// with dates) or an image (a fixed layer), their band (or the bands combined, and band_reducer) and the scale,
	// offset and unit written
	function dataParameters(e) {
		var d = state.data, p = {};
		p[e.static ? 'image' : 'collection'] = e.col;
		p.band = e.reducer ? e.bands.slice() : e.band;
		if (e.reducer) p.band_reducer = e.reducer;
		var scale = numberOf(d.scale, t('bandScale')), offset = numberOf(d.offset, t('bandOffset'));
		if (scale !== null) p.band_scale = scale;
		if (offset !== null) p.band_offset = offset;
		if (String(d.unit || '').trim()) p.unit = String(d.unit).trim();
		return p;
	}

	// The pixel filters of the panel for the variable of the catalog REF: without the topographic correction when it
	// cannot have it (sensors.no_topographic: the zones, the RdNBR of MODIS), as the user keeps it for the others
	function qualityFor(ref) {
		var e = ref === undefined || ref === null ? null : mo.byRef(ref);  // none: without it
		var topo = state.quality.topographic && !(e && !mo.noTopographic(e));  // to leave out
		var ndsi = state.quality.snow_ndsi && !(e && mo.SNOW_NDSI[e.sensor]);  // the snow by its NDSI, too
		var harm = state.quality.harmonize && !(e && !mo.noHarmonize(e));  // Landsat 5 and 7 harmonized, too
		var seven = state.quality.landsat7 && !(e && e.sensor === 'Landsat');  // Landsat 7 after 2003, too
		var zenith = 'view_zenith' in state.quality && !(e && !mo.noViewZenith(e));  // the view zenith angle, too
		if (!topo && !ndsi && !harm && !seven && !zenith) return state.quality;
		var q = {};
		for (var k in state.quality) {
			if (!(k === 'topographic' && topo) && !(k === 'snow_ndsi' && ndsi) && !(k === 'harmonize' && harm) &&
				!(k === 'landsat7' && seven) && !(k === 'view_zenith' && zenith)) {
				q[k] = state.quality[k];
			}
		}
		return q;
	}

	// The pixel filters of the panel as the services take them (sensors.QUALITY): the Cloud Score+ only for Sentinel-2;
	// the topographic correction when it is on and the entry E can have it
	function qualityParameters(sensor, e) {
		var q = {};
		mo.FILTERS.forEach(function (f) { q[f] = Boolean(state.quality[f]); });
		// the water: 'qa' or 'permanent' when the user chose one (the default, true: its flags, the permanent water in
		// the burn severity)
		if (state.quality.water === 'qa' || mo.waterPermanent(state.quality)) q.water = state.quality.water;
		if (sensor === 'Sentinel-2') q.cloud_score = state.quality.cloud_score;
		if (state.quality.topographic && e && !mo.noTopographic(e)) q.topographic = true;
		if (state.quality.snow_ndsi && state.quality.snow && mo.SNOW_NDSI[sensor]) q.snow_ndsi = state.quality.snow_ndsi;
		// Landsat 5 and 7 harmonized: on by default in the package (sensors.OPTIONS), so false only when unchecked
		if (!state.quality.harmonize && e && !mo.noHarmonize(e)) q.harmonize = false;
		if (state.quality.landsat7 && sensor === 'Landsat') q.landsat7 = state.quality.landsat7;  // true, 'gap' or 'fill'
		// the view zenith angle of the daily surface reflectance of MODIS: when it is not the default (40)
		if (e && !mo.noViewZenith(e) && mo.viewZenithOf(e, state.quality) !== mo.VIEW_ZENITH_DEFAULT) {
			q.view_zenith = mo.viewZenithOf(e, state.quality) === null ? false : mo.viewZenithOf(e, state.quality);
		}
		return q;
	}

	// The pixel filters of a profile of the entry E with the variable OE on the right axis as the services take them:
	// one quality for both variables (services._other_spec), resolved for each one (sensors.filters). Of each filter,
	// the value of the panel (with fixed filters on the left, SCF, CF or data by ID, which ignore it: that chosen for the
	// right axis) if it gives both axes those the app computes them with (the panel's, otherQuality), else 'auto' (on,
	// but for the variable that measures what it removes: the snow of the NDVI, not that of the NDSI, as the QGIS plugin
	// writes them); in NOTES, a filter that no value gives both axes as the app computes them (checked for a left
	// variable that measures what it removes, as the right one does: the app leaves it out of the right axis). The
	// Cloud Score+ when an axis is of Sentinel-2
	function profileQuality(e, oe, notes) {
		var fixed = mo.fixedFilters(e);
		var left = mo.filters(e, state.quality), right = mo.filters(oe, otherQuality(oe));
		var q = {};
		mo.FILTERS.forEach(function (f) {
			var panel = Boolean(fixed ? (state.chosenQuality ? state.chosenQuality[f] : true) : state.quality[f]);
			var fits = [panel, 'auto'].filter(function (v) {
				var one = {};
				one[f] = v;
				return mo.filters(e, one)[f] === left[f] && mo.filters(oe, one)[f] === right[f];
			});
			q[f] = fits.length ? fits[0] : panel;
			if (!fits.length) notes.push(fmt(t('paramsOtherFilter'), mo.entryName(oe), t(f)));
		});
		// the water chosen (sensors.water_mode), when the left variable does not measure it (services._other_spec
		// gives it to the right axis too, which leaves it out if it measures water)
		if (q.water && (state.quality.water === 'qa' || state.quality.water === 'permanent') && left.water) q.water = state.quality.water;
		if (e.sensor === 'Sentinel-2' || oe.sensor === 'Sentinel-2') q.cloud_score = state.quality.cloud_score;
		if (state.quality.topographic && !mo.noTopographic(e)) q.topographic = true;  // the right axis too, if it can
		if (state.quality.snow_ndsi && state.quality.snow && mo.SNOW_NDSI[e.sensor]) q.snow_ndsi = state.quality.snow_ndsi;
		// off for both axes, if either can have it (services._other_spec passes false on to the right axis)
		if (!state.quality.harmonize && (!mo.noHarmonize(e) || !mo.noHarmonize(oe))) q.harmonize = false;
		if (state.quality.landsat7 && e.sensor === 'Landsat') q.landsat7 = state.quality.landsat7;
		// the view zenith angle, when either axis can have it and it is not the default (services._other_spec)
		var axis = !mo.noViewZenith(e) ? e : !mo.noViewZenith(oe) ? oe : null;
		if (axis && mo.viewZenithOf(axis, state.quality) !== mo.VIEW_ZENITH_DEFAULT) {
			q.view_zenith = mo.viewZenithOf(axis, state.quality) === null ? false : mo.viewZenithOf(axis, state.quality);
		}
		return q;
	}

	// The conditions of «Only the pixels where» and of the land cover mask as the services take them (where), or null:
	// over PERIOD (whereArgs; default, that of the panel), written in those on a variable with dates only with OWN (an
	// analysis without dates of its own: a fixed layer)
	function whereParameters(period, own) {
		var conditions = whereArgs(period);
		if (!conditions) return null;
		return conditions.map(function (c) {
			if (mo.isLandcover(c)) return c;
			var out = variableParameters(mo.byRef(c.ref));
			['min', 'max', 'classes', 'exclude'].forEach(function (k) { if (c[k] !== undefined) out[k] = c[k]; });
			if (own && c.period) out.period = c.period;
			return out;
		});
	}

	// The options of Map (metric, temporal aggregation and metric between years) of the entry E: none for a fixed layer
	function mapParameters(p, e) {
		if (e.static) return;
		p.metric = state.mapMetric;
		p.temporal = state.temporal;
		if (state.temporal !== 'period') p.interannual = state.interannual;
	}

	// The parameters of the analysis ANALYSIS of the panel as the services take them (parameters.make): {parameters,
	// notes (what is missing to compute it)}; an Error with what the panel cannot compute (a date, a limit...)
	function parametersOf(analysis) {
		var p = {}, notes = [];
		if (ANALYSES[analysis].takes.indexOf('region') >= 0) {
			if (regionLoad) notes.push(t('loadingRegion'));  // not the region before, which is still in the panel
			else if (state.regionSpec) p.region = copyOf(state.regionSpec);
			else notes.push(t('paramsNoRegion'));
		}
		if (analysis === 'transect') {
			if (state.line) p.line = copyOf(state.line);
			else notes.push(t('paramsNoLine'));
		}
		if (analysis === 'burn_severity') {  // the sensor, or MODIS and its collection, Terra or Aqua (only the RdNBR)
			var modis = mo.RDNBR_MODIS.indexOf(state.fireSensor) >= 0;
			p.sensor = modis ? 'Modis' : state.fireSensor;
			if (modis) p.collection = state.fireSensor;
			p.start = state.fireBefore[0];
			p.end = state.fireBefore[1];
			p.other_start = state.fireAfter[0];
			p.other_end = state.fireAfter[1];
			p.index = state.fireIndex;
			if (state.fireMetric !== 'median') p.metric = state.fireMetric;  // the default of burn_severity
			if (state.fireSeasonOn) p.season = state.fireSeason.slice();
			p.quality = qualityParameters(p.sensor);
			if (state.quality.topographic && p.sensor === 'Landsat') p.quality.topographic = true;  // its NBR
			if (!state.quality.harmonize && p.sensor === 'Landsat') p.quality.harmonize = false;  // on by default (landsat7: qualityParameters)
			var fireWhere = whereParameters(state.fireBefore, false);  // over the period before the fire, as the package
			if (fireWhere) p.where = fireWhere;
			if (state.offsetSpec) p.offset_region = copyOf(state.offsetSpec);
			else if (state.offsetRegion) notes.push(fmt(t('paramsNoOffset'), state.offsetName));
			return {parameters: ordered(p), notes: notes};
		}
		var kind = analysis === 'area_by_class' ? state.areaKind : null;
		if (kind === 'landcover') {
			var m = mo.landcoverMap(state.areaMap);
			p.landcover = m.key;
			p.year = state.areaYear || mo.landcoverDefaultYear(m);
			if (state.areaChangeOn) p.other_year = state.areaOther || mo.landcoverDefaultYear(m);
			return {parameters: ordered(p), notes: notes};
		}
		var e = entry();
		if (e.problem) throw new Error(e.problem);
		var source = e.custom ? dataParameters(e) : variableParameters(e);
		for (var k in source) p[k] = source[k];
		if (!e.static) {  // a fixed layer has no dates
			p.start = state.period[0];
			p.end = state.period[1];
			if (state.seasonOn) p.season = state.season.slice();
		}
		// the variable of the right axis of a profile: the pixel filters of both axes
		var oe = analysis === 'time_series' && isProfile() && state.doyOther !== 'none' ? mo.byRef(state.doyOther) : null;
		if (oe) p.quality = profileQuality(e, oe, notes);
		else if (!e.custom && !mo.fixedFilters(e)) p.quality = qualityParameters(e.sensor, e);
		else if (!e.custom && e.sensor === 'Landsat' && state.quality.landsat7) {  // SCF, CF
			p.quality = {landsat7: state.quality.landsat7};
		}
		var where = whereParameters(null, e.static);
		if (where) p.where = where;
		if (analysis === 'compare_map' || analysis === 'compare_series') {
			p.other_start = state.other[0];
			p.other_end = state.other[1];
		}
		if (['map_layer', 'rgb_map', 'compare_map', 'region_stats', 'transect'].indexOf(analysis) >= 0 ||
			kind === 'breaks') {
			mapParameters(p, e);
		}
		// the standardized anomaly: each period by years and their mean, as the panel computes it (mo.checkZ, its errors;
		// services._z_check: no temporal, no interannual)
		if (analysis === 'compare_map' && state.zOn && !e.static) {
			mo.checkZ({temporal: state.temporal, period: state.period}, state.zDetrend, state.other);
			p.z = true;
			if (state.zDetrend) p.detrend = true;  // against the line of the reference years
			delete p.interannual;
			if (state.zFdr) p.fdr = mo.checkFdr(state.zFdr);  // only its significant pixels
		}
		if (analysis === 'region_stats' ? !state.statsWhole : analysis === 'trend_table' && state.trendZones) {
			// the zones of Gradients: a fixed layer cut at the breaks, or its classes
			if (state.zoneCover) {
				var cover = mo.landcoverMapOf({landcover: state.zoneCover, year: state.zoneYear});
				p.zones = {landcover: cover[0].key, year: cover[1]};
			} else {
				var z = zoneEntry();
				p.zones = variableParameters(z);
				if (!mo.isCategorical(z)) p.zones.breaks = mo.checkBreaks(state.zoneBreaks);
			}
		}
		if (kind === 'breaks') {
			p.breaks = mo.checkBreaks(state.areaBreaks);
			if (state.areaStep !== 'none' && !e.static) {  // each step has its own map: no metric between the years
				p.step = state.areaStep;
				delete p.temporal;
				delete p.interannual;
			}
		}
		if (kind === 'trend') p.trend = true;
		if (analysis === 'time_series' || analysis === 'compare_series' || analysis === 'anomalies') {
			p.step = state.step;
			p.metric = state.stepMetric;
			p.stat = state.stat;
		}
		if (analysis === 'recovery_metrics') {  // the event, the step and the reference of the recovery (mo.recoveryCheck)
			var c = mo.recoveryCheck(state.recoveryStep, state.recoveryEvent, state.period[0], state.period[1],
				state.recoveryRef, state.recoveryEq, state.recoveryStep === 'annual' ?
					mo.seasonUsed(entry(), state.seasonOn ? state.season : null) : state.seasonOn ? state.season : null);
			p.event = c[1];
			p.step = c[0];
			p.metric = state.stepMetric;
			p.stat = state.stat;
			p.reference_years = c[2];
			p.equilibrium = c[3];
			if (state.recoveryDirection !== 'auto') p.direction = state.recoveryDirection;
			if (state.recoveryRing) {
				var rr = ringOptions();
				p.ring = {gap: rr.gap, width: rr.width};
			} else if (state.recoveryControl) {
				var parts = state.recoveryParts;
				if (parts && parts.region === state.region && parts.control === state.recoveryControl) {
					p.region = copyOf(parts.spec);  // both features, by their names
					p.affected = parts.affected_name;
					p.control = parts.control_name;
				} else {
					notes.push(t('recControlParams'));
				}
			}
			if (state.info && state.info.n > 1) notes.push(fmt(t('recManyParams'), state.info.n));
		}
		if (analysis === 'anomalies') {  // the reference (the whole period unless given) and the threshold of |z|
			var an = mo.anomalyCheck(state.step, state.period[0], state.period[1], anomalyReference(),
				state.anomalyThreshold);
			if (anomalyReference()) p.reference = an[1];
			p.threshold = an[2];
		}
		if (analysis === 'breaks_map') {
			var ys = periodYears(state.period), ch = changeOptions(ys[0], ys[1]);
			p.metric = state.changeMetric;
			['direction', 'sort', 'min_magnitude', 'max_duration', 'change_years'].forEach(function (k) {
				if (ch[k] !== null) p[k] = ch[k];
			});
			[['max_segments', 'maxSegments'], ['recovery_threshold', 'recoveryThreshold'], ['pval_threshold',
				'pvalThreshold']].forEach(function (k) {
				if (ch[k[0]] !== mo.LANDTRENDR[k[1]]) p[k[0]] = ch[k[0]];
			});
		}
		if (analysis === 'image_count') p.step = state.step;
		if (analysis === 'time_series' && state.doy && state.step !== 'annual') {  // a line per year, or the profile
			p.doy = true;
			if (isProfile()) {
				p.interannual = state.doyBetween === 'years' ? 'median' : state.doyBetween;
				if (oe) {  // its collection when it is not that of its variable and sensor alone (catalog.find)
					p.other_variable = oe.index;
					p.other_sensor = oe.sensor;
					if (mo.findEntry(oe.index, oe.sensor) !== oe) p.other_collection = oe.col;
					var same = mo.findEntry(oe.index, oe.sensor, oe.col);  // two entries of one collection (LST of MOD11A1)
					if (same !== oe) notes.push(fmt(t('paramsOtherSame'), mo.entryName(oe), oe.col, mo.entryName(same)));
				}
			}
		}
		if (analysis === 'trend_table' || analysis === 'trend_map' || kind === 'trend') {
			p.step = state.trendStep;
			if (analysis !== 'trend_table' && state.trendStep !== 'annual') {
				p.part = state.trendStep === '16-day' && state.trendPart > 23 ? 23 : state.trendPart;
			}
			p.metric = state.trendMetric;
			if (state.trendTest !== 'mk') p.test = state.trendTest;
			if (analysis !== 'area_by_class' && deseasonalizing()) p.deseasonalize = true;
			if (analysis !== 'trend_table' && String(state.trendMinYears || '').trim()) p.min_years = Number(state.trendMinYears);
		}
		if (analysis === 'trend_table') p.stat = state.stat;
		if (['time_series', 'compare_series', 'trend_table', 'anomalies', 'recovery_metrics'].indexOf(analysis) >= 0 &&
			state.minCoverage !== null) {
			p.min_coverage = state.minCoverage;
		}
		if (['compare_series', 'trend_table', 'anomalies', 'recovery_metrics'].indexOf(analysis) >= 0 && state.commonPixels) {
			p.common_pixels = true;
		}
		if (state.tide && p.step === 'annual' && (analysis === 'time_series' || analysis === 'trend_table')) p.tide = 'm2';
		if (analysis === 'time_series' && state.ringOn) {
			var ring = ringOptions();
			p.ring = {gap: ring.gap, width: ring.width};
		}
		if (kind === 'trend' && state.fdr) p.fdr = mo.checkFdr(state.fdr);  // of its classes
		if (analysis === 'trend_map') {
			p.output = state.output;
			if (state.fdr) p.fdr = mo.checkFdr(state.fdr);  // a number (a decimal comma too); an error if not valid
			else if (state.significant) p.alpha = 0.05;
		}
		if (analysis === 'timelapse') {
			p.step = state.animStep;
			p.metric = state.animMetric;
			if (!state.sameColours) p.same_colours = false;  // (true: the default of timelapse)
		}
		if (ANALYSES[analysis].takes.indexOf('percentiles') >= 0) rangeParameters(p, analysis);
		return {parameters: ordered(p), notes: notes};
	}

	// The colour range of the panel in P (left out at the defaults of the services: maps.STRETCH, or maps.RGB_STRETCH
	// for the true colour, and no ends); the true colour takes no minimum nor maximum in the app
	function rangeParameters(p, analysis) {
		var cr = colourRange();
		var pcts = analysis === 'rgb_map' ? rgbPcts(cr) : cr.pcts;
		var defaults = analysis === 'rgb_map' ? mo.RGB_STRETCH : mo.STRETCH;
		if (pcts[0] !== defaults[0] || pcts[1] !== defaults[1]) p.percentiles = pcts.slice();
		if (analysis !== 'rgb_map') {
			if (cr.vmin !== null) p.vmin = cr.vmin;
			if (cr.vmax !== null) p.vmax = cr.vmax;
		}
	}

	// Show: the parameters of the analysis chosen in the box, as JSON (parameters.make), to copy them
	function showParameters() {
		state.paramsReport = parametersReport(state.analysis);
		render();
	}

	// What Show writes for the analysis NAME: its parameters in the box (state.paramsText) and the report of Show
	function parametersReport(name) {
		var report = {shown: name, notes: [], skipped: [], loading: Boolean(regionLoad || infoOf)};
		try {
			var out = parametersOf(name);
			report.json = {monitoreo: mo.CATALOG.about.version, analysis: name, parameters: out.parameters};
			state.paramsText = JSON.stringify(report.json);
			report.notes = out.notes;
		} catch (err) {
			report.error = err.message || String(err);
			state.paramsText = '';  // not those of another analysis
		}
		report.text = state.paramsText;
		return report;
	}

	// The value V of the option NAME as one of the ITEMS of its select (in any case, as the services take the texts):
	// SET with it and true; else listed as not applied, with the options of the app, and false
	function choose(name, v, items, set, skip) {
		function key(x) {
			return String(x).trim().toLowerCase();
		}
		var found = items.filter(function (i) { return key(i) === key(v); });
		if (!found.length) {
			skip(name, fmt(t('notOption'), items.join(', ')));
			return false;
		}
		set(found[0]);
		return true;
	}

	// areas._point: V as [lon, lat] (two numbers, in degrees), or an Error naming KEY
	function pointOf(v, key) {
		var p = Array.isArray(v) && v.length === 2 ? v.map(Number) : [];
		if (p.length !== 2 || !p.every(isFinite)) {
			throw new Error(key + ' is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not ' + JSON.stringify(v));
		}
		return p;
	}

	function bboxOf(v) {
		var b = Array.isArray(v) && v.length === 4 ? v.map(Number) : [];
		if (b.length !== 4 || !b.every(isFinite)) {
			throw new Error('bbox is [west, south, east, north] in degrees, e.g. [-3.62, 36.86, -3.5, 36.93]; not ' +
				JSON.stringify(v));
		}
		return b;
	}

	// The boxes V of a region ({name: [west, south, east, north]}: areas.named_boxes) as a GeoJSON FeatureCollection
	function boxesOf(v) {
		var names = v && typeof v === 'object' && !Array.isArray(v) ? Object.keys(v) : [];
		if (!names.length) {
			throw new Error('boxes is a dictionary of boxes by their names, {"Casa de Campo": [west, south, east, north], ' +
				'"Coca": [...]}; not ' + JSON.stringify(v));
		}
		return {type: 'FeatureCollection', features: names.map(function (name) {
			var b = bboxOf(v[name]);
			if (!name.trim() || names.filter(function (n) { return n.trim() === name.trim(); }).length > 1) {
				throw new Error('boxes: each box has a name of its own, not ' + JSON.stringify(name));
			}
			return {type: 'Feature', properties: {name: name.trim()}, geometry: {type: 'Polygon', coordinates: [[
				[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]]]}};
		})};
	}

	// The region R of the parameters (areas.region) as the region of the panel: a protected area (wdpa_id), an
	// administrative unit (admin1, admin2, admin3), seas (sea, by their MRGIDs or names), the ecoregion, island, sea or
	// biome (within a bbox: its part in the map view) at a point, a box (bbox, with its name), several boxes with their
	// names (boxes) or polygons (geojson). Earth Engine is asked for the region (its names, its area), not
	// for the analysis. SKIP lists the regions the app cannot use (a file, a country...). PARTS: the parameters of a
	// recovery with affected and control, two features of the GeoJSON by their names: the region is the affected one
	// and the control of the panel the other (services.recovery_metrics)
	function applyRegion(r, skip, parts) {
		function refuse(reason) {
			skip('region', reason, r);
		}
		var isObject = r && typeof r === 'object' && !Array.isArray(r);
		var keys = isObject ? REGION_KEYS.filter(function (k) { return r[k] !== null && r[k] !== undefined; }) : [];
		if (keys.length !== 1) {  // areas.check
			return refuse((isObject ? 'give one region: ' : 'give the region as a dictionary with one of: ') +
				REGION_KEYS.join(', '));
		}
		if (keys[0] === 'boxes') {  // as the polygons of a GeoJSON, with their names
			try {
				r = {geojson: boxesOf(r.boxes), within: r.within};
			} catch (err) {
				return refuse(err.message || String(err));
			}
			if (r.within === null || r.within === undefined) delete r.within;
			keys = ['geojson'];
		}
		var k = keys[0], v = r[k], within = r.within === null || r.within === undefined ? null : r.within;
		if (k === 'file') return refuse(t('regionFile'));
		if (PERIMETER_KEYS.indexOf(k) >= 0) return refuse(fmt(t('regionPerimeter'), k));
		var usable = ['wdpa_id', 'admin1', 'admin2', 'admin3', 'sea', 'sea_at', 'ecoregion_at', 'island_at', 'bbox',
			'geojson'].indexOf(k) >= 0 && within === null;
		var biome = k === 'biome_at' && within && typeof within === 'object' && within.bbox !== undefined &&
			Object.keys(within).length === 1;  // as a click on the map: its part in the map view
		if (!usable && !biome) return refuse(t('regionKind'));
		var spec = copyOf(r);
		try {
			if (k === 'wdpa_id') {
				var ids = (Array.isArray(v) ? v : [v]).map(Number);
				if (!ids.length || ids.some(function (x) { return !isFinite(x) || x !== Math.round(x); })) {
					throw new Error('wdpa_id is the WDPA ID (SITE_ID) of a protected area, or a list of them; not ' +
						JSON.stringify(v));
				}
				state.mode = 'wdpa';
				state.wdpaItems = null;
				var load = loadRegion();
				mo.wdpaGeometries(ids).evaluate(function (info, error) {
					if (!regionCame(load)) return;
					if (error) {
						refuse(String(error));
						render();
						return fail(error);
					}
					var fc;
					try {
						fc = mo.wdpaRegion(info);
					} catch (err) {
						refuse(err.message || String(err));
						render();
						return message(err.message || String(err), true);
					}
					var names = info.features.map(function (f) { return f.properties.name; });
					state.wdpaId = ids[0];
					state.wdpaText = names[0] || state.wdpaText;
					setRegion(fc, names.join(', '), spec);
				});
			} else if (k === 'admin1' || k === 'admin2' || k === 'admin3') {
				var codes = Array.isArray(v) ? v : [v];
				if (codes.length !== 1) throw new Error(t('regionOne'));
				var level = Number(k.slice(-1));
				// level 3: a municipality of Spain, its code of the INE of 5 digits (an error that says so if not)
				var code = level === 3 ? mo.municipalityCodes(codes)[0] : Number(codes[0]);
				if (level !== 3 && !isFinite(code)) {
					throw new Error(k + ' is the GAUL code of an administrative unit; not ' + JSON.stringify(v));
				}
				state.mode = 'admin';
				state.adminLevel = level;
				state.adminCode = code;
				state.adminItems = null;
				setRegion(mo.adminRegion(level, code), null, spec, undefined, level);
			} else if (k === 'sea' || k === 'sea_at') {  // the seas of the IHO (Marine Regions): their credits shown
				var seas = k === 'sea' ? mo.seaRegion(v) : mo.seaAt.apply(null, pointOf(v, k));  // an error if not
				state.mode = 'sea';
				state.seaItems = null;
				state.seaId = k === 'sea' && !Array.isArray(v) && isFinite(Number(v)) ? Number(v) : null;
				setRegion(seas, null, spec, undefined, 'sea');
			} else if (k === 'ecoregion_at' || k === 'island_at') {
				var at = pointOf(v, k);
				state.mode = k === 'island_at' ? 'island' : 'ecoregion';
				setRegion(k === 'island_at' ? mo.islandAt(at[0], at[1]) : mo.ecoregionAt(at[0], at[1]), null, spec);
			} else if (k === 'biome_at') {
				var point = pointOf(v, k), inside = mo.bboxRegion(bboxOf(within.bbox)).geometry(mo.WITHIN_MAX_ERROR);
				state.mode = 'biome';
				setRegion(mo.withinRegion(mo.biomeAt(point[0], point[1], inside), inside), null, spec, ' · ' + t('mapView'));
			} else if (k === 'bbox') {
				state.mode = 'view';
				var called = r.name === null || r.name === undefined ? t('mapView') : String(r.name);
				setRegion(mo.bboxRegion(bboxOf(v), called), called, spec);
			} else {  // areas._features_from_geojson: a geometry, a Feature or a FeatureCollection, each named
				var g = typeof v === 'string' ? JSON.parse(v) : v;
				var feats = g.type === 'FeatureCollection' ? g.features : g.type === 'Feature' ? [g] :
					[{type: 'Feature', geometry: g, properties: {}}];
				var names = feats.map(function (f, i) {
					var props = f.properties || {};
					var name = r.name_field ? props[r.name_field] : props.name !== undefined ? props.name : props.NAME;
					return String(name === undefined || name === null ? i + 1 : name);
				});
				state.mode = 'draw';
				var of = function (keep) {
					var i = names.indexOf(String(keep));
					return i < 0 ? null : ee.FeatureCollection([ee.Feature(ee.Geometry(feats[i].geometry, null, false),
						{name: names[i]})]);
				};
				if (parts) {  // the affected feature as the region and the control as the control of the recovery
					var affected = of(parts.affected), control = of(parts.control);
					if (!affected || !control) {
						skip(affected ? 'control' : 'affected', fmt(t('recPartMissing'), names.join(', ')),
							affected ? parts.control : parts.affected);
					} else {
						// the region of the panel is the affected feature (its spec too, for the other analyses); the
						// spec of both is kept while this region and control are those of the panel: the parameters
						// of the recovery give it again, with affected and control
						var one = copyOf(spec), ai = names.indexOf(String(parts.affected));
						one.geojson = {type: 'FeatureCollection', features: [feats[ai]]};
						setRegion(affected, String(parts.affected), one);
						state.recoveryControl = control;
						state.recoveryName = String(parts.control);
						state.recoveryParts = {region: affected, control: control, spec: spec,
							affected_name: String(parts.affected), control_name: String(parts.control)};
						return;
					}
				}
				setRegion(ee.FeatureCollection(feats.map(function (f, i) {
					return ee.Feature(ee.Geometry(f.geometry, null, false), {name: names[i]});
				})), names.join(', '), spec);
			}
			drawing.setShown(state.mode === 'draw');
		} catch (err) {
			refuse(err.message || String(err));
		}
	}

	// The data of Earth Engine by their ID of the parameters O (collection or image, band...): read (asynchronous),
	// then their band, scale, offset and unit set, or listed with SKIP. Returns what the panel computes then (a fixed
	// layer for an image)
	function applyData(o, skip) {
		var key = o.collection !== undefined ? 'collection' : 'image';
		if (o.collection !== undefined && o.image !== undefined) {
			skip('image', 'give collection (images with dates) or image (a fixed image), not both');
		}
		if (o.sensor !== undefined) skip('sensor', 'only for a variable of the catalog (variable and sensor)');
		var id = mo.assetId(o[key]);
		if (!id) {
			skip(key, 'give the ID of an image or a collection of images of Earth Engine');
			return entry();
		}
		if (!isData()) state.theme = 'earth_engine';
		readAsset(id, function (error, info) {
			if (error) return skip(key, error.message || String(error));
			var d = state.data;
			d.use = key === 'image' || !info.dated ? 'image' : 'collection';
			if (key === 'collection' && d.use === 'image') {  // variable.check_asset
				skip(key, info.type === 'image' ? id + ' is an image, not a collection of images: give it as an image (a ' +
					'fixed layer, without dates: maps, GeoTIFFs and statistics of the region)' : id + ' is a collection of ' +
					'images without dates (tiles): give it as an image (their mosaic, a fixed layer, without dates)');
			}
			var bands = mo.bandsOf(o.band);
			var missing = bands.filter(function (b) { return info.bands.indexOf(b) < 0; });
			var reducer = String(o.band_reducer === undefined ? '' : o.band_reducer).trim().toLowerCase();
			if (missing.length) {
				skip('band', id + ' has no band ' + missing.join(', ') + ': its bands are ' + info.bands.join(', '));
			} else if (bands.length > 1) {  // variable.check_bands
				if (mo.BAND_REDUCERS.indexOf(reducer) < 0) {
					skip('band', id + ": give band_reducer, 'sum' or 'mean', to combine its " + bands.length + ' bands (' +
						bands.join(', ') + ') into one value on each pixel');
				} else {
					d.combine = reducer;
					d.chosen = bands.slice();
					d.band = bands[0];
				}
			} else if (bands.length === 1) {
				d.band = bands[0];
				if (reducer) {
					skip('band_reducer', 'band_reducer combines several bands: give two or more in band (a list, or a text ' +
						'with commas)');
				}
			}
			[['band_scale', 'scale', 'bandScale'], ['band_offset', 'offset', 'bandOffset']].forEach(function (x) {
				if (o[x[0]] === undefined) return;
				try {
					var n = numberOf(o[x[0]], t(x[2]));
					d[x[1]] = n === null ? '' : String(n);
				} catch (err) {
					skip(x[0], err.message || String(err));
				}
			});
			if (o.unit !== undefined) {
				var unit = String(o.unit).trim();
				try {
					if (unit) mo.udunitsText(unit, id);  // its error now, as customEntry would give it
					d.unit = unit;
				} catch (err) {
					skip('unit', err.message || String(err));
				}
			}
		});
		return {custom: true, static: key === 'image'};
	}

	// What the parameters O compute: a variable of the catalog (catalog.find) chosen in its theme, or the data of
	// Earth Engine by their ID (applyData); without them, the variable of the panel. Returns its entry
	function applySource(o, skip) {
		var data = ['image', 'band', 'band_reducer', 'band_scale', 'band_offset', 'unit'];
		if (o.variable !== undefined || o.ref !== undefined) {
			var what = o.variable !== undefined ? o.variable : o.ref;
			data.forEach(function (k) {  // services.make_spec
				if (o[k] !== undefined) {
					skip(k, k + ': only for the data of Earth Engine given by their ID (collection or image, instead of ' +
						'variable and sensor); ' + what + ' is a variable of the catalog');
				}
			});
			var e;
			try {
				e = mo.findEntry(o.variable, o.sensor, o.collection, o.ref);
				if (e.two_periods) throw new Error(fmt(t('twoPeriods'), e.index));
			} catch (err) {  // parameters.check: the variable, the sensor and the collection with the reason
				['variable', 'sensor', 'collection', 'ref'].forEach(function (k) {
					if (o[k] !== undefined) skip(k, err.message || String(err));
				});
				return entry();
			}
			if (isData() || (state.theme !== 'all' && state.theme !== e.theme)) state.theme = e.theme;
			setVariable(e.ref);
			return e;
		}
		if (o.collection !== undefined || o.image !== undefined) return applyData(o, skip);
		['sensor'].concat(data).forEach(function (k) { if (o[k] !== undefined) skip(k, t('noSource')); });
		return entry();
	}

	// The burn severity of the parameters O (OPTIONS: with the defaults of the services): the index, the sensor (and,
	// for MODIS, its collection, Terra or Aqua) and the metric, the median. Returns the entry of the index (fireEntry)
	function applyFire(o, options, skip) {
		var index = state.fireIndex;
		try {
			index = mo.burnIndex(options.index);
		} catch (err) {
			skip('index', err.message || String(err));
		}
		var sensor = mo.BURN_SENSORS[index].filter(function (s) {
			return mo.nameKey(s) === mo.nameKey(options.sensor);
		})[0];
		var fireSensor = state.fireSensor;
		var onlyModis = 'collection is only for the index RdNBR with sensor Modis (MODIS/061/MOD09GA, Terra, or ' +
			'MODIS/061/MYD09GA, Aqua)';
		if (!sensor) {
			try {
				mo.burnIndex(index, options.sensor);
			} catch (err) {
				skip('sensor', err.message || String(err));
			}
			if (o.collection !== undefined) skip('collection', onlyModis);
			if (mo.RDNBR_MODIS.indexOf(fireSensor) >= 0 && index !== 'RdNBR') fireSensor = 'Landsat';  // as fireWidgets
		} else if (sensor === 'Modis') {
			fireSensor = mo.RDNBR_MODIS[0];  // Terra, unless the collection is that of Aqua
			if (o.collection !== undefined) {
				choose('collection', o.collection, mo.RDNBR_MODIS, function (c) { fireSensor = c; }, skip);
			}
		} else {
			fireSensor = sensor;
			if (o.collection !== undefined) skip('collection', onlyModis);
		}
		state.fireIndex = index;
		state.fireSensor = fireSensor;
		choose('metric', options.metric, FIRE_METRICS, function (m) { state.fireMetric = m; }, skip);
		['perimeter', 'burned_min', 'min_ha', 'seed', 'largest'].forEach(function (k) {
			if (o[k] !== undefined) skip(k, t('inResults'));
		});
		state.offsetRegion = state.offsetName = state.offsetSpec = null;  // none, the default of the services
		if (o.offset_region !== undefined) skip('offset_region', t('offsetApply'));
		return fireEntry();
	}

	// The pixel filters QUALITY of the parameters (sensors.QUALITY: those not given, on; 'auto', on unless the variable
	// of the entry E measures what the filter removes) for E: not for those with fixed filters (SCF, CF, the fixed
	// layers, the data by ID), but for the variable of the right axis of a PROFILE (those chosen, otherQuality; 'auto',
	// on: the right axis leaves out that of what it measures)
	function applyQuality(e, quality, skip, profile, burn) {
		var fixed = mo.fixedFilters(e);
		if (fixed && !profile) {  // their own filters; of Landsat (SCF, CF), Landsat 7 after 2003 yes
			var own = e.sensor === 'Landsat' && !e.custom && quality && typeof quality === 'object' &&
				!Array.isArray(quality);
			state.quality.landsat7 = own && mo.landsat7(quality) ? (mo.landsat7Mode(quality) === 'all' ? true :
				mo.landsat7Mode(quality)) : false;
			state.quality.harmonize = true;  // the default of the others (not for the SCF and the CF: their own thresholds)
			if (quality !== undefined && !(own && Object.keys(quality).every(function (k) { return k === 'landsat7'; }))) {
				skip('quality', e.custom ? t('customFilters') : t('fixedFilters'));
			}
			return;
		}
		// harmonize: on unless given false, as the package (sensors.OPTIONS); the water: off for what measures it
		// (sensors.defaults)
		var q = {clouds: true, water: Boolean(fixed) || !mo.measures('water', e), snow: true, aerosols: true, cloud_score: 0.6, harmonize: true};
		if (quality !== undefined && (!quality || typeof quality !== 'object' || Array.isArray(quality))) {
			skip('quality', 'the pixel filters are a dictionary, e.g. {"clouds": true, "snow": false}');
		} else if (quality !== undefined) {
			Object.keys(quality).forEach(function (k) {
				var v = quality[k], one = {};
				one[k] = v;
				if (mo.FILTERS.indexOf(k) >= 0) {  // 'auto' with fixed filters: on (for the right axis)
					var auto = Boolean(fixed) || !mo.measures(k, e);
					if (k === 'water' && (mo.isOff(v) || ['permanent', 'qa'].indexOf(String(v).toLowerCase()) >= 0)) {
						var m = String(v).toLowerCase();  // its three states (sensors.water_mode)
						q.water = mo.isOff(v) ? false : m;
					} else {
						q[k] = String(v).toLowerCase() === 'auto' ? auto : Boolean(v);
					}
				} else if (k === 'cloud_score' && (v === null || typeof v === 'number')) {
					q.cloud_score = v;
				} else if (k === 'topographic' && (v === true || v === false || v === null)) {
					q.topographic = Boolean(v);
				} else if ((k === 'harmonize' || k === 'landsat7') && (v === true || v === false || v === null ||
						(typeof v === 'string' && ['true', 'yes', 'on', '1', 'false', 'no', 'off', '0', ''].concat(
							k === 'landsat7' ? ['all', 'gap', 'fill'] : []).indexOf(v.trim().toLowerCase()) >= 0))) {
					try {  // sensors.check_harmonize, check_landsat7: only for the variables that can have them
						if (k === 'harmonize') mo.checkHarmonize(e, one);
						else mo.checkLandsat7(e, one);
						q[k] = k === 'harmonize' ? mo.harmonize(one) :
							['gap', 'fill'].indexOf(mo.landsat7Mode(one)) >= 0 ? mo.landsat7Mode(one) : mo.landsat7(one);
					} catch (err) {
						skip('quality', err.message, one);
					}
				} else if (k === 'snow_ndsi') {
					try { q.snow_ndsi = mo.snowNdsi(one); } catch (err) { skip('quality', err.message, one); }
				} else if (k === 'view_zenith') {  // the daily surface reflectance of MODIS: degrees, or false (off)
					try {
						var vz = mo.viewZenith(one);
						if (vz !== null && vz !== 'off' && mo.noViewZenith(e) && !profile) {  // a profile: for its right axis
							throw new Error(mo.noViewZenith(e));
						}
						q.view_zenith = vz === 'off' ? false : vz;
					} catch (err) { skip('quality', err.message, one); }
				} else {
					skip('quality', k === 'cloud_score' ? fmt(t('badNumber'), k, v) : t('noWidget'), one);
				}
			});
		}
		if (fixed) state.chosenQuality = q;
		else mo.FILTERS.forEach(function (f) { state.quality[f] = q[f]; });
		state.quality.cloud_score = q.cloud_score;
		state.quality.topographic = Boolean(q.topographic);
		state.quality.snow_ndsi = q.snow_ndsi || null;
		state.quality.view_zenith = q.view_zenith === undefined ? null : q.view_zenith;  // null: the default
		state.quality.harmonize = Boolean(q.harmonize);
		state.quality.landsat7 = q.landsat7 === 'gap' || q.landsat7 === 'fill' ? q.landsat7 : Boolean(q.landsat7);
	}

	// The period, the other period (of a comparison; for a fire, the periods before and after it) and the season of
	// the parameters O
	function applyDates(analysis, o, skip) {
		var fire = analysis === 'burn_severity';
		var first = fire ? state.fireBefore : state.period, second = fire ? state.fireAfter : state.other;
		[['start', first, 0], ['end', first, 1], ['other_start', second, 0], ['other_end', second, 1]].forEach(function (x) {
			if (o[x[0]] === undefined) return;
			var text = String(o[x[0]]).trim();
			if (!mo.isDate(text)) return skip(x[0], fmt(t('badDate'), text));
			x[1][x[2]] = text;
		});
		if (fire) state.fireSeasonOn = false;
		else state.seasonOn = false;
		if (o.season === undefined) return;
		var season = (Array.isArray(o.season) ? o.season : String(o.season).split('/')).map(function (s) {
			return String(s).trim();
		});
		if (season.length !== 2 || !season.every(function (s) { return mo.isMonthDay(s); })) {
			return skip('season', fmt(t('badDate'), JSON.stringify(o.season)));
		}
		if (fire) {  // the season of each year of both periods of the fire
			state.fireSeasonOn = true;
			state.fireSeason = season;
		} else {
			state.seasonOn = true;
			state.season = season;
		}
	}

	// The conditions WHERE of the parameters (variable.where_specs and the land cover mask): one on a variable (between
	// two values, or the classes of a categorical layer kept or left out) and one of land cover; computed over the
	// PERIOD of the analysis (of a fire, that before it; its own period only for a fixed layer E without dates: then
	// that of the panel)
	function applyWhere(where, e, o, skip, period) {
		state.whereOn = false;
		state.landcoverOn = false;
		if (where === undefined) return;
		var onVariable = false, onLandcover = false;
		(Array.isArray(where) ? where : [where]).forEach(function (c) {
			function refuse(reason) {
				skip('where', reason, c);
			}
			if (!c || typeof c !== 'object' || Array.isArray(c)) {
				return refuse('each condition of where is a dictionary with variable (and sensor), and min and/or max (or, ' +
					'for a categorical layer, classes or exclude), or with landcover, year and exclude (the land covers to ' +
					'leave out) or classes (those to keep)');
			}
			if (mo.isLandcover(c)) {
				if (onLandcover) return refuse(t('whereOne'));
				try {
					var lc = mo.landcoverCheck(c);
				} catch (err) {
					return refuse(err.message || String(err));
				}
				state.landcoverOn = onLandcover = true;
				setLandcoverMap(lc[0].key);
				state.landcoverYear = lc[1];
				state.landcoverUse = mo.landcoverKeeps(c) ? 'classes' : 'exclude';
				state.landcoverChosen[state.landcoverUse] = lc[2].reduce(function (chosen, k) {
					return landcoverToggle(lc[0], chosen, k, true);
				}, []);
				return;
			}
			if (onVariable) return refuse(t('whereOne'));
			var we;
			try {
				we = mo.findEntry(c.variable, c.sensor, c.collection, c.ref);
				if (we.two_periods) throw new Error(fmt(t('twoPeriods'), we.index));
			} catch (err) {
				return refuse(err.message || String(err));
			}
			if (mo.isCategorical(we)) {
				var keep = c.classes !== undefined && c.classes !== null ? 'classes' :
					c.exclude !== undefined && c.exclude !== null ? 'exclude' : null;
				if (!keep) return refuse(fmt(t('noCodes')));
				try {
					state.whereCodes = mo.checkClasses(we, c[keep], keep).join(', ');
				} catch (err) {
					return refuse(err.message || String(err));
				}
				state.whereKeep = keep;
			} else {
				if ((c.min === undefined || c.min === null) && (c.max === undefined || c.max === null)) {
					return refuse('the condition on ' + c.variable + ' of where needs min, max or both');
				}
				state.whereMin = c.min === undefined || c.min === null ? '' : String(c.min);
				state.whereMax = c.max === undefined || c.max === null ? '' : String(c.max);
			}
			state.whereOn = onVariable = true;
			state.whereRef = we.ref;
			// its own period: that of the panel, for a fixed layer without dates (as the app computes the condition)
			if (Array.isArray(c.period) && c.period.length === 2 && e && e.static && o.start === undefined &&
				o.end === undefined) {
				state.period = c.period.map(String);
			} else if (c.period !== undefined && c.period !== null && JSON.stringify(c.period) !==
				JSON.stringify(period)) {
				refuse(t('whereOwn'));
			}
			if (['metric', 'temporal', 'interannual', 'season', 'quality'].some(function (k) {
				return c[k] !== undefined && c[k] !== null;
			})) {
				refuse(t('whereOwn'));
			}
		});
	}

	// The options of the analysis ANALYSIS of the parameters O (OPTIONS: with the defaults of the services) of the
	// entry E, in the groups of the panel that compute it
	function applyOptions(analysis, e, o, options, skip, version) {
		function lower(v) {
			return typeof v === 'string' ? v.trim().toLowerCase() : v;
		}
		// the metric NAME of the images, or of each step or year: the only one of the variable, if it has one (SCF)
		function metric(name, set) {
			if (e && e.metric) {
				if (o[name] !== undefined && lower(o[name]) !== e.metric) {
					skip(name, e.index + ' (' + e.sensor + ") only takes the metric '" + e.metric + "'");
				}
				return set(e.metric);
			}
			choose(name, options[name], metricsOf(e || entry()), set, skip);
		}
		// the step, one of ITEMS: annual for a variable with one value per year (oneAYear), as services.with_defaults;
		// another one given is said, with the reason of the services (its list in the panel has only the annual one)
		var of = e || entry(), yearly = oneAYear(of);
		function refused(name) {
			try {
				mo.checkStep(of.metric, lower(o[name]), of);
			} catch (err) {
				skip(name, err.message || String(err));
				return true;
			}
			return false;
		}
		function step(items, set) {
			if (yearly && o.step !== undefined) refused('step');
			choose('step', yearly ? 'annual' : options.step, items, set, skip);
		}
		function mapOptions() {
			metric('metric', function (m) { state.mapMetric = m; });
			if (yearly && o.temporal !== undefined && refused('temporal')) state.temporal = 'period';
			else choose('temporal', options.temporal, mo.TEMPORAL, function (v) { state.temporal = v; }, skip);
			choose('interannual', options.interannual, METRICS, function (v) { state.interannual = v; }, skip);
		}
		function part() {  // of the year of the trends: none for the year (or 0, its only part: trends.parts)
			if (state.trendStep === 'annual') {
				if (o.part !== undefined && Number(o.part) !== 0) {
					skip('part', 'part is a month (1-12) with step monthly, 1-23 with 16-day; none (or 0) with annual');
				}
				return;
			}
			if (o.part !== undefined) choose('part', o.part, mo.parts(state.trendStep), function (v) { state.trendPart = v; }, skip);
		}
		function minYearsOf() {  // the years with data of each pixel of the map of a trend (empty: the default)
			state.trendMinYears = '';
			if (o.min_years === undefined || o.min_years === null) return;
			try {
				state.trendMinYears = String(mo.checkMinYears(o.min_years, 1000));  // those of the period: when it is made
			} catch (err) {
				skip('min_years', err.message || String(err));
			}
		}
		function significance() {  // the app takes the trends as significant with p < 0.05
			if (o.alpha !== undefined && Number(o.alpha) !== 0.05) skip('alpha', t('onlyAlpha'));
		}
		function fdrOf(alpha) {  // the false discovery rate of the trend, instead of ALPHA
			state.fdr = null;
			if (o.fdr === undefined || o.fdr === null) return;
			try {
				state.fdr = mo.checkFdr(o.fdr, alpha);
				state.fdrQ = String(state.fdr);
				state.significant = false;  // one threshold of the p-values
			} catch (err) {
				skip('fdr', err.message || String(err));
			}
		}
		// the colour range: that given, or the defaults of the services (maps.STRETCH and no ends)
		function colours() {
			state.pctLo = String(mo.STRETCH[0]);
			state.pctHi = String(mo.STRETCH[1]);
			state.rangeMin = state.rangeMax = '';
			state.pctSet = o.percentiles !== undefined;
			if (o.percentiles !== undefined) {
				try {
					var pcts = mo.checkPercentiles(o.percentiles);
					state.pctLo = String(pcts[0]);
					state.pctHi = String(pcts[1]);
				} catch (err) {
					skip('percentiles', err.message || String(err));
				}
			}
			['vmin', 'vmax'].forEach(function (name) {
				if (o[name] === undefined) return;
				if (analysis === 'rgb_map') return skip(name, t('rgbNoEnds'));
				if (typeof o[name] !== 'number' || !isFinite(o[name])) return skip(name, name + ' is a number');
				state[name === 'vmin' ? 'rangeMin' : 'rangeMax'] = String(o[name]);
			});
			if (analysis === 'timelapse') state.sameColours = o.same_colours !== false;
		}
		if (ANALYSES[analysis].takes.indexOf('percentiles') >= 0) colours();
		if (ANALYSES[analysis].takes.indexOf('min_coverage') >= 0) {  // the minimum coverage of the steps, or none
			state.minCoverage = null;
			try {
				var least = mo.checkLeast(o.min_coverage);  // the default, a fraction, or 0 (all of them)
				state.minCoverage = least[1] ? null : least[0] || 0;
			} catch (err) {
				skip('min_coverage', err.message || String(err));
			}
		}
		if (ANALYSES[analysis].takes.indexOf('common_pixels') >= 0) state.commonPixels = Boolean(o.common_pixels);
		if (ANALYSES[analysis].takes.indexOf('tide') >= 0) state.tide = Boolean(o.tide);
		if (analysis === 'map_layer' || analysis === 'compare_map') state.mapLayer = 'index';
		if (analysis === 'rgb_map') state.mapLayer = 'rgb';
		if (['map_layer', 'rgb_map', 'compare_map', 'region_stats', 'transect'].indexOf(analysis) >= 0) mapOptions();
		if (analysis === 'compare_map') {  // the map in standardized anomalies (services.compare_map with z)
			state.zOn = false;
			state.zFdr = null;
			state.zDetrend = false;
			if (o.z !== undefined && typeof o.z !== 'boolean') skip('z', 'z is true or false');
			else if (o.z) {
				state.zOn = true;
				if (o.detrend !== undefined && typeof o.detrend !== 'boolean') skip('detrend', 'detrend is true or false');
				else state.zDetrend = Boolean(o.detrend);
				if (o.fdr !== undefined && o.fdr !== null) {
					try {
						state.zFdr = mo.checkFdr(o.fdr);
						state.zFdrQ = String(state.zFdr);
					} catch (err) {
						skip('fdr', err.message || String(err));
					}
				}
				if (state.temporal !== 'period') {
					skip('temporal', 'z takes each period by years already: give no temporal');
					state.temporal = 'period';
				}
				if (o.interannual !== undefined && lower(o.interannual) !== 'mean') {
					skip('interannual', 'z takes the mean of the years of each period: give no interannual');
				}
				state.interannual = 'mean';
			}
			if (!state.zOn && o.fdr !== undefined && o.fdr !== null) {
				skip('fdr', 'fdr is for the comparison in standardized anomalies (z true)');
			}
			if (!state.zOn && o.detrend) skip('detrend', 'detrend is for the comparison in standardized anomalies (z true)');
		}
		if (analysis === 'timelapse') {
			step(mo.ANIMATION_STEPS, function (v) { state.animStep = v; });
			metric('metric', function (m) { state.animMetric = m; });
		}
		if (analysis === 'image_count') step(mo.STEPS, function (v) { state.step = v; });
		if (analysis === 'time_series' || analysis === 'compare_series' || analysis === 'anomalies') {
			step(analysis !== 'compare_series' ? mo.STEPS : mo.TREND_STEPS, function (v) { state.step = v; });
			metric('metric', function (m) { state.stepMetric = m; });
			choose('stat', options.stat, STATS, function (v) { state.stat = v; }, skip);
		}
		if (analysis === 'recovery_metrics') {  // its event, step, reference years, equilibrium and control ring
			if (o.event !== undefined) state.recoveryEvent = String(o.event);
			step(Object.keys(mo.STEPS_PER_YEAR), function (v) { state.recoveryStep = v; });
			metric('metric', function (m) { state.stepMetric = m; });
			choose('stat', options.stat, STATS, function (v) { state.stat = v; }, skip);
			state.recoveryRef = String(o.reference_years !== undefined ? o.reference_years : 3);
			state.recoveryEq = String(o.equilibrium !== undefined ? o.equilibrium : 0.05);
			state.recoveryDirection = 'auto';
			if (o.direction !== undefined && o.direction !== null) {
				choose('direction', o.direction, mo.RECOVERY_DIRECTIONS, function (v) { state.recoveryDirection = v; }, skip);
			}
			state.recoveryRing = false;
			state.recoveryControl = state.recoveryName = null;  // the control is that of the parameters, or none
			if (o.ring !== undefined && o.ring !== false && o.ring !== null) {
				try {
					var rring = mo.checkRing(o.ring);
					if (!mo.ringDefault(rring)) throw new Error(t('ringOnly'));
					state.recoveryRing = true;
					state.ringGap = String(rring.gap);
					state.ringWidth = String(rring.width);
				} catch (err) {
					skip('ring', err.message || String(err));
				}
			}
			// affected and control: two features of a region in GeoJSON (applyRegion), unless the ring is the control
			var own = !state.recoveryRing && o.region && typeof o.region === 'object' && o.region.geojson !== undefined;
			['affected', 'control', 'pairs'].forEach(function (k) {
				if (o[k] !== undefined && o[k] !== null && !(own && k !== 'pairs')) skip(k, t('recControlApply'));
			});
		}
		if (analysis === 'breaks_map') {  // the filters of the changes and the options of LandTrendr
			metric('metric', function (m) { state.changeMetric = m; });
			choose('direction', options.direction, mo.CHANGE_DIRECTIONS, function (v) { state.changeDirection = v; }, skip);
			choose('sort', options.sort, mo.CHANGE_SORTS, function (v) { state.changeSort = v; }, skip);
			var span = periodYears(state.period), whole = {max_segments: mo.LANDTRENDR.maxSegments,
				recovery_threshold: mo.LANDTRENDR.recoveryThreshold, pval_threshold: mo.LANDTRENDR.pvalThreshold};
			[['min_magnitude', 'changeMin'], ['max_duration', 'changeDuration'], ['max_segments', 'changeSegments'],
				['recovery_threshold', 'changeRecovery'], ['pval_threshold', 'changePval']].forEach(function (k) {
				var name = k[0], one = {};
				state[k[1]] = whole[name] === undefined ? '' : String(whole[name]);
				if (o[name] === undefined || o[name] === null) return;
				one[name] = o[name];
				try {
					state[k[1]] = String(mo.checkChanges(one, 1, 99)[name]);
				} catch (err) {
					skip(name, err.message || String(err));
				}
			});
			state.changeFirst = state.changeLast = '';
			if (o.change_years !== undefined && o.change_years !== null) {
				try {
					var years = mo.checkChanges({change_years: o.change_years}, Math.min(span[0], span[1] - 5), span[1]).change_years;
					state.changeFirst = String(years[0]);
					state.changeLast = String(years[1]);
				} catch (err) {
					skip('change_years', err.message || String(err));
				}
			}
		}
		if (analysis === 'anomalies') {  // its reference period and threshold (services.anomalies)
			var ref = o.reference;
			state.anomalyStart = state.anomalyEnd = '';
			if (ref !== undefined && ref !== null) {
				try {
					var days = mo.referenceDays(ref);
					state.anomalyStart = days[0];
					state.anomalyEnd = days[1];
				} catch (err) {
					skip('reference', t('anomalyRefNote'));
				}
			}
			var th = o.threshold === undefined || o.threshold === null ? 1.5 : Number(o.threshold);
			if (th > 0 && isFinite(th)) state.anomalyThreshold = String(th);
			else skip('threshold', 'threshold > 0');
			if (o.min_years !== undefined && Number(o.min_years) !== 3) skip('min_years', 'the app takes 3 reference years at least');
		}
		if (analysis === 'time_series') {  // a line per year over the days of the year, or the seasonal profile
			state.doy = Boolean(o.doy);
			state.doyBetween = 'years';
			state.doyOther = 'none';
			if (o.interannual !== undefined) {
				choose('interannual', o.interannual, BETWEEN, function (v) { state.doyBetween = v; }, skip);
			}
			if (o.other_variable !== undefined) {
				try {  // services.time_series: OTHER_SENSOR, by default SENSOR
					var oe = mo.findEntry(o.other_variable, o.other_sensor !== undefined ? o.other_sensor :
						e && !e.custom ? e.sensor : null, o.other_collection !== undefined ? o.other_collection : null);
					if (oe.static || oe.two_periods) throw new Error(t('withDates'));
					if (mo.isYearly(oe)) throw new Error(fmt(t('noDaysOfYear'), oe.index));  // not in its list
					if (!rightAxisOk(oe)) throw new Error(t('sumOther'));
					state.doyOther = oe.ref;
					if (state.doyBetween === 'years') state.doyBetween = 'median';
				} catch (err) {
					skip('other_variable', err.message || String(err));
					if (o.other_sensor !== undefined) skip('other_sensor', err.message || String(err));
					if (o.other_collection !== undefined) skip('other_collection', err.message || String(err));
				}
			} else {
				if (o.other_sensor !== undefined) skip('other_sensor', 'other_sensor is the sensor of other_variable');
				if (o.other_collection !== undefined) skip('other_collection', 'other_collection is the collection of ' +
					'other_variable');
			}
			state.ringOn = false;  // the control ring: its gap and width
			if (o.ring !== undefined && o.ring !== false) {
				try {
					var ring = mo.checkRing(o.ring);
					if (!mo.ringDefault(ring)) throw new Error(t('ringOnly'));
					state.ringOn = true;
					state.ringGap = String(ring.gap);
					state.ringWidth = String(ring.width);
				} catch (err) {
					skip('ring', err.message || String(err));
				}
			}
		}
		if (analysis === 'trend_table' || analysis === 'trend_map') {
			step(mo.TREND_STEPS, function (v) { state.trendStep = v; });
			metric('metric', function (m) { state.trendMetric = m; });
			choose('test', options.test, mo.TREND_TESTS, function (v) { state.trendTest = v; }, skip);
			minYearsOf();
			state.deseasonalize = false;
			if (o.deseasonalize) {
				try {
					mo.checkDeseasonalize(true, state.trendStep);
					state.deseasonalize = true;
				} catch (err) {
					skip('deseasonalize', err.message || String(err));
				}
			}
		}
		if (analysis === 'trend_table') {
			choose('stat', options.stat, STATS, function (v) { state.stat = v; }, skip);
			significance();
		}
		if (analysis === 'trend_map') {
			part();
			choose('output', options.output, mo.OUTPUTS, function (v) { state.output = v; }, skip);
			if (o.alpha === undefined) state.significant = false;
			else if (Number(o.alpha) === 0.05) state.significant = true;
			else skip('alpha', t('onlyAlpha'));
			fdrOf(state.significant ? 0.05 : null);
		}
		if (analysis === 'region_stats' || analysis === 'trend_table') {  // the zones of Gradients
			var zones = o.zones, whole = zones === undefined || zones === null;  // those of the region
			if (analysis === 'region_stats') state.statsWhole = whole;
			else state.trendZones = !whole;
			if (!whole) {
				try {
					if (!zones || typeof zones !== 'object' || Array.isArray(zones)) throw new Error(t('zonesFixed'));
					var known = ['variable', 'sensor', 'collection', 'ref', 'breaks'];
					if (zones.landcover) {  // the broad land covers of a land cover map
						var cover = mo.landcoverMapOf(zones);
						state.zoneCover = cover[0].key;
						state.zoneYear = cover[1];
						known = ['landcover', 'year'];
					} else {
						state.zoneCover = null;
						var z = mo.findEntry(zones.variable, zones.sensor, zones.collection, zones.ref);
						if (!z.static) throw new Error(t('zonesFixed'));
						if (mo.isCategorical(z) && zones.breaks !== undefined && zones.breaks !== null) {
							throw new Error('the classes of ' + z.index + ' (' + z.sensor + ') are its own (a categorical layer, ' +
								'of class codes): give no breaks');
						}
						if (!mo.isCategorical(z)) state.zoneBreaks = mo.checkBreaks(zones.breaks).join(', ');
						state.zoneRef = z.ref;
					}
					if (Object.keys(zones).some(function (k) {
						return known.indexOf(k) < 0 && zones[k] !== null;
					})) {
						skip('zones', t('zonesFixed'));
					}
				} catch (err) {
					skip('zones', err.message || String(err));
				}
			}
		}
		if (analysis === 'area_by_class') {  // a land cover map, the variable cut at some values, its trend or its classes
			var other = o.breaks !== undefined || o.trend ? 'give one of landcover, breaks or trend' : null;
			if (o.landcover !== undefined) {
				try {
					var m = mo.landcoverMap(o.landcover);
					var years = mo.landcoverYears(m);
					state.areaKind = 'landcover';
					state.areaMap = m.key;
					state.areaYear = mo.landcoverDefaultYear(m);
					if (o.year !== undefined) choose('year', o.year, years, function (y) { state.areaYear = y; }, skip);
					state.areaChangeOn = o.other_year !== undefined && choose('other_year', o.other_year, years,
						function (y) { state.areaOther = y; }, skip);
				} catch (err) {
					skip('landcover', err.message || String(err));
				}
				if (o.breaks !== undefined) skip('breaks', other);
				if (o.trend) skip('trend', other);
				if (o.step !== undefined) skip('step', t('areaNoStep'));
				return;
			}
			['year', 'other_year'].forEach(function (k) {
				if (o[k] !== undefined) skip(k, k + ': only with a land cover map (landcover)');
			});
			if (o.breaks !== undefined) {
				try {
					state.areaBreaks = mo.checkBreaks(o.breaks).join(', ');
					state.areaKind = 'breaks';
				} catch (err) {
					skip('breaks', err.message || String(err));
				}
				if (o.trend) skip('trend', other);
				options.metric = o.metric !== undefined ? o.metric : 'median';  // that of its map, as map_layer
				mapOptions();
				state.areaStep = 'none';  // the whole period, unless a step is given
				if (o.step !== undefined) {
					if (mo.unusedAreaStep(version)) skip('step', fmt(t('oldAreaStep'), version));
					else choose('step', o.step, mo.AREA_STEPS, function (v) { state.areaStep = v; }, skip);
				}
			} else if (o.trend) {
				state.areaKind = 'trend';
				step(mo.TREND_STEPS, function (v) { state.trendStep = v; });
				part();
				options.metric = o.metric !== undefined ? o.metric : 'mean';  // that of each year, as trend_map
				metric('metric', function (m) { state.trendMetric = m; });
				choose('test', options.test, mo.TREND_TESTS, function (v) { state.trendTest = v; }, skip);
				minYearsOf();
				significance();
				fdrOf(o.alpha !== undefined && Number(o.alpha) !== 0.05 ? o.alpha : null);
			} else {
				state.areaKind = 'classes';  // those of a categorical layer
				if (o.step !== undefined) skip('step', t('areaNoStep'));
			}
		}
	}

	// Apply: the panel set from the parameters TEXT (JSON of any tool, parameters.read): the analysis chosen and every
	// option it takes, the others of the services with their defaults, without computing; what cannot be applied is
	// listed under the box with the reason (parameters.check): not a parameter of that analysis in the app, an output,
	// a variable or a sensor that is not in the catalog, a region the app cannot use, a value its select does not have
	function applyParameters(text) {
		var report = {applied: null, notes: [], skipped: []};
		state.paramsReport = report;
		var p;
		try {
			p = mo.readParameters(text);
		} catch (err) {
			report.error = err.message || String(err);
			return render();
		}
		var given = p.analysis;
		var analysis = typeof given === 'string' && ALIASES.hasOwnProperty(given) ? ALIASES[given] : given;
		if (typeof analysis !== 'string' || !ANALYSES.hasOwnProperty(analysis)) {
			report.error = mo.PARAMETER_ANALYSES.indexOf(given) >= 0 ? fmt(t('noAnalysis'), given) :
				'unknown analysis ' + (given === null ? 'None' : typeof given === 'string' ? "'" + given + "'" : given) +
				': the parameters say which one in "analysis", one of ' + mo.PARAMETER_ANALYSES.join(', ');
			return render();
		}
		var a = ANALYSES[analysis], o = {}, options = {}, k;
		function skip(name, reason, value) {
			report.skipped.push({name: name, value: arguments.length > 2 ? value : p.parameters[name], reason: reason});
		}
		Object.keys(p.parameters).forEach(function (name) {
			var v = p.parameters[name];
			if (v === null || v === undefined) return;  // left empty: the value of the services (readme.call_args)
			if (mo.PARAMETER_OUTPUTS.indexOf(name) >= 0) return skip(name, t('anOutput'));
			if (a.takes.indexOf(name) < 0) return skip(name, fmt(t('notParameter'), analysis));
			o[name] = v;
		});
		report.applied = {given: given, analysis: analysis};
		state.open[a.group] = true;  // the section of its button unfolds
		if (p.monitoreo && p.monitoreo !== mo.CATALOG.about.version) {
			report.notes.push(fmt(t('paramsVersion'), p.monitoreo, mo.CATALOG.about.version));
		}
		for (k in a.defaults) options[k] = a.defaults[k];
		for (k in o) options[k] = o[k];
		computed(analysis);
		state.compareOn = analysis === 'compare_map' || analysis === 'compare_series';
		var landcover = analysis === 'area_by_class' && o.landcover !== undefined;  // a land cover map: no variable
		var e = analysis === 'burn_severity' ? applyFire(o, options, skip) : applySource(o, skip);
		if (!landcover) applyQuality(e, o.quality, skip, analysis === 'time_series' && o.other_variable !== undefined,
			analysis === 'burn_severity');
		applyDates(analysis, o, skip);
		applyOptions(analysis, e, o, options, skip, p.monitoreo);
		// a view zenith angle for a profile whose right axis cannot have it either: said, not ignored (sensors.view_zenith)
		// (the right axis only with a line per year of a time series: else a right axis left by an earlier one is not)
		var vz = state.quality.view_zenith;
		var right = analysis === 'time_series' && state.doy && state.doyOther !== 'none' ? state.doyOther : 'none';
		if (!landcover && vz !== null && vz !== undefined && vz !== false && e && mo.noViewZenith(e) &&
				(right === 'none' || mo.noViewZenith(mo.byRef(right)))) {
			skip('quality', right === 'none' ? mo.noViewZenith(e) :
				fmt(t('noZenithAxes'), mo.noViewZenith(e), mo.noViewZenith(mo.byRef(right))), {view_zenith: vz});
			state.quality.view_zenith = null;
		}
		if (a.takes.indexOf('where') >= 0) {
			applyWhere(o.where, e, o, skip, analysis === 'burn_severity' ? state.fireBefore : state.period);
		}
		if (o.region !== undefined) {
			applyRegion(o.region, skip, analysis === 'recovery_metrics' && !state.recoveryRing && (o.affected !== undefined &&
				o.affected !== null || o.control !== undefined && o.control !== null) ? o : null);
		}
		if (o.line !== undefined) skip('line', t('lineDrawn'));
		render();
	}

	// What Show or Apply said: the analysis set and its button, the notes, and what was not applied and why
	function reportWidgets() {
		var r = state.paramsReport;
		if (!r) return [];
		if (r.error) return [ui.Label(r.error, {fontSize: '12px', color: '#b00020', whiteSpace: 'pre-wrap'})];
		var warn = {fontSize: '12px', color: '#b06000', whiteSpace: 'pre-wrap'};
		var w = [];
		if (r.shown) w.push(ui.Label(fmt(t(r.updated ? 'paramsUpdated' : 'paramsShown'), r.shown), SMALL));
		if (r.applied) {
			var a = ANALYSES[r.applied.analysis];
			w.push(ui.Label((r.applied.given !== r.applied.analysis ? fmt(t('paramsAlias'), r.applied.given,
				r.applied.analysis) + ' ' : '') + fmt(t('paramsSet'), r.applied.analysis, t(a.group), t(a.button)),
				{fontSize: '12px', color: '#1a73e8'}));
		}
		r.notes.forEach(function (n) { w.push(ui.Label(n, warn)); });
		if (r.json) {  // the box has one line: the same, one parameter per line, to read and check them
			w.push(ui.Label(t('paramsReadable'), SMALL));
			// a line per parameter, each value in one line (a region of many vertices is not hundreds of lines), wrapped
			var p = r.json.parameters, lines = Object.keys(p).map(function (k) {
				return '  ' + JSON.stringify(k) + ': ' + JSON.stringify(p[k]);
			});
			w.push(ui.Label('{"monitoreo": ' + JSON.stringify(r.json.monitoreo) + ', "analysis": ' +
				JSON.stringify(r.json.analysis) + ', "parameters": {\n' + lines.join(',\n') + '\n}}', {fontSize: '11px',
				fontFamily: 'monospace', whiteSpace: 'pre-wrap', color: '#333', backgroundColor: '#f5f5f5', padding: '4px',
				margin: '0 8px', maxWidth: '330px'}));
		}
		if (r.skipped.length) {
			w.push(ui.Label(t('paramsNotApplied'), {fontSize: '12px', color: '#b06000', fontWeight: 'bold'}));
			r.skipped.forEach(function (s) { w.push(ui.Label('· ' + mo.parametersText([s]), warn)); });
		}
		return w;
	}

	// The parameters of the analysis as JSON, the same in every tool (monitoreo.parameters): the analysis (the last one
	// computed, or another), Show (its parameters in the box, to copy them: the Code Editor has no clipboard nor
	// files) and Apply (those pasted in the box), with what they said
	function parametersWidgets() {
		var w = [];
		w.push(ui.Label(t('paramsHelp'), SMALL, mo.CATALOG.about.manual + (state.lang === 'en' ?
			'/Earth-Engine-app#parameters-of-the-analysis' : '/App-de-Earth-Engine#parámetros-del-análisis')));
		analysisSelect = select(Object.keys(ANALYSES).map(function (name) {
			return {value: name, label: name + ' · ' + t(ANALYSES[name].group)};
		}), state.analysis, function (v) { state.analysis = v; }, '270px');
		w.push(row(ui.Label(t('paramsAnalysis')), analysisSelect));
		var box = ui.Textbox({placeholder: t('paramsHint'), value: state.paramsText,
			onChange: function (v) { state.paramsText = v; }, style: {stretch: 'horizontal', margin: '4px 0'}});  // as wide as the panel
		paramsBox = box;
		w.push(box);
		w.push(row(button(t('paramsShow'), showParameters), button(t('paramsApply'), function () {
			state.paramsText = box.getValue() || '';
			applyParameters(state.paramsText);
		}), button(t('paramsClear'), function () {
			state.paramsText = '';
			state.paramsReport = null;
			render();
		})));
		paramsSaid = ui.Panel(reportWidgets(), ui.Panel.Layout.flow('vertical'));
		return w.concat([paramsSaid]);
	}

	// About ---------------------------------------------------------------------------------------------------------

	// The disclaimer of every tool (monitoreo.about.DISCLAIMER), with the link to its section of the manual
	function disclaimer() {
		var a = mo.CATALOG.about;
		return ui.Label(t('disclaimer') + ': ' + a.disclaimer[state.lang], SMALL, a.limitations[state.lang]);
	}

	function aboutWidgets() {
		var a = mo.CATALOG.about;
		var w = [];
		w.push(ui.Label(a.description[state.lang], SMALL));
		w.push(ui.Label(a.acknowledgements[state.lang], SMALL));
		w.push(ui.Label(t('cite') + ': ' + a.citation, SMALL, 'https://doi.org/' + a.doi));
		w.push(disclaimer());
		w.push(row(ui.Label(t('manual'), {fontSize: '12px'}, a.manual + (state.lang === 'en' ? '/Earth-Engine-app' :
			'/App-de-Earth-Engine')),
			ui.Label(t('repository'), {fontSize: '12px'}, a.repository)));
		a.logos.forEach(function (url) {
			w.push(ui.Label({value: 'MonitorEO', imageUrl: url, style: {margin: '8px'}}));
		});
		return w;
	}

	// The panel of controls, rebuilt from STATE when something changes its options --------------------------------

	// the top of the panel (the title, the language, the feedback), filled again at each render, and the sections under
	// it: the panel itself is never cleared, so that a click does not take the page back to its top
	var top = ui.Panel([], ui.Panel.Layout.flow('vertical'), {padding: '0', margin: '0'});
	var SECTIONS = ['region', 'variable', 'pixels', 'map', 'areas', 'gradients', 'animation', 'series', 'trends',
		'changes', 'recovery', 'fire', 'params', 'about'];
	var built = false;

	// The metrics chosen that the variable has not: those of the snow days and of the snow melt-out day ('days', 'melt'),
	// left by such a variable (setVariable), and the sum of a variable with a total, go back to the first ones (Earth Engine stops at a list without its value)
	function resetMetrics() {
		if (entry().metric) return;
		var first = {mapMetric: 'median', stepMetric: 'mean', trendMetric: 'mean', animMetric: 'median',
			changeMetric: 'median'};
		Object.keys(first).forEach(function (k) {
			if (metricsOf(entry()).indexOf(state[k]) < 0) state[k] = first[k];
		});
	}

	function render() {
		resetMetrics();
		queryButton.setLabel(t(querying ? 'queryOn' : 'query'));  // in the language of the panel
		if (!built) {  // once: the top and the sections, in their order
			controls.add(top);
			SECTIONS.forEach(function (key) {
				var s = sectionOf(key);
				controls.add(s.head);
				controls.add(s.content);
			});
			built = true;
		}
		top.clear();
		if (narrow) top.add(ui.Panel(navRow('controls'), ui.Panel.Layout.flow('horizontal')));
		var fb = mo.CATALOG.about.feedback;
		top.add(row(ui.Label('MonitorEO', {fontWeight: 'bold', fontSize: '22px', stretch: 'horizontal'}),
			button(t('language'), function () {
				state.lang = state.lang === 'es' ? 'en' : 'es';
				render();
			})));
		top.add(ui.Label(t('subtitle'), SMALL));
		// what to do first, as the groups are folded: the region, the variable, then an analysis and its button
		top.add(ui.Label(t('firstSteps'), {fontSize: '12px', color: '#1a73e8', whiteSpace: 'pre-wrap'}));
		// the version of the package that the app was built from, and the date of its release (build.py)
		top.add(ui.Label(fmt(t('version'), mo.CATALOG.about.version, mo.CATALOG.about.released),
			{fontSize: '11px', color: '#777'}));
		// suggestions and errors: an issue of GitHub or the anonymous form, filled with the app and its version
		top.add(button(fb[state.lang].button, function () {
			state.feedbackOpen = !state.feedbackOpen;
			render();
		}));
		if (state.feedbackOpen) {
			top.add(ui.Label('→ ' + fb[state.lang].issue, {fontSize: '12px', margin: '2px 8px'}, fb.links.issue));
			top.add(ui.Label('→ ' + fb[state.lang].form, {fontSize: '12px', margin: '2px 8px'}, fb.links.form));
		}
		var pixels = filterWidgets().concat(landcoverWidgets(), whereWidgets());
		fillSection('region', t('region'), regionWidgets(), state.regionName);
		fillSection('variable', t('sectionVariable'), variableWidgets(), variableSummary());
		fillSection('pixels', t('sectionPixels'), pixels, pixelSummary());
		fillSection('map', t('map'), mapWidgets());
		fillSection('areas', t('areas'), areaWidgets());
		fillSection('gradients', t('gradients'), gradientWidgets());
		fillSection('animation', t('animation'), animationWidgets());
		fillSection('series', t('series'), seriesWidgets());
		fillSection('trends', t('trends'), trendWidgets());
		fillSection('changes', t('changes'), changeWidgets());
		fillSection('recovery', t('recovery'), recoveryWidgets());
		fillSection('fire', t('fire'), fireWidgets());  // in every theme, folded unless opened (a fire is any place)
		fillSection('params', t('params'), parametersWidgets());
		fillSection('about', t('about'), aboutWidgets());
	}

	// What is chosen in the variable and in the pixel filters, shown on the title of their section while it is folded
	function variableSummary() {
		var e = entry();
		return e.problem ? '' : [e.index || e.col, e.sensor].filter(function (x) { return x; }).join(' · ');
	}

	function pixelSummary() {
		try {
			return whereText() || '';
		} catch (err) {
			return '';
		}
	}

	render();

	// A narrow window (a phone), or wide again: Earth Engine calls this when the app starts and when the window
	// changes size, with its width in pixels
	if (ui.root.onResize) {
		ui.root.onResize(function (device) {
			var n = Boolean(device && device.width && device.width < NARROW_WIDTH);
			if (n === narrow) return;
			narrow = n;
			view = resultsOpen ? 'results' : 'controls';
			render();
			layout();
			reframe();
		});
	}
})();
