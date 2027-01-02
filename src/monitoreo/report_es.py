"""The texts of the printable report (monitoreo.report) in Spanish, for the assistant.

report.item_facts, its methods and its tables are written in English, as the README of the results; here are their
translations: METHODS (by the key of report.METHODS), LABELS (the names of the facts and the headers of the tables, the
same as those of the page of the assistant, ui/assistant.html), and the rules of the texts of the facts (RULES, by their
label). A text without a translation stays in English: a report never fails, nor loses a fact, because of its language.
tests/test_report_es.py checks that nothing is left in English in the facts that the code writes.
"""

import os
import re

from . import classes, landcover, publish, report, warnings_es, wiki
from .publish import MONTHS, MONTHS_ES, MONTHS_SHORT, SEVERITY_CLASSES_ES, STEPS_ES, UNIT_WORDS_ES

ZONAL = ', como las estadísticas zonales por grupo de geemap'
METHODS = {
	'time_series': 'Para cada paso de tiempo, la métrica temporal de las imágenes del paso en cada píxel y, sobre la '
	               'región, el estadístico espacial de esos valores.',
	'image_count': 'Para cada paso de tiempo, las imágenes del paso sobre la región y, en cada píxel, las imágenes con un '
	               'valor válido tras los filtros de píxel (su número): sobre la región, la media de ese número en los '
	               'píxeles con al menos una, y la fracción de los píxeles de la región con al menos una.',
	'recovery_metrics': 'La serie temporal de la zona afectada (y de la de control, y de su diferencia), con sus huecos '
	                    'rellenados por interpolación lineal, descompuesta con un STL robusto (Cleveland et al. 1990); '
	                    'sobre la serie desestacionalizada y su tendencia, las métricas de Marcos et al. (2023): la '
	                    'referencia (mediana ± MAD de los años anteriores al evento), S95 o impacto (el extremo del primer '
	                    'año, su percentil 5 en un descenso y 95 en un aumento, menos la mediana: negativo, un descenso), el '
	                    'efecto mínimo (el más leve de ese año), los tiempos DIT, RRT y RET, la parte recuperada, las '
	                    'anomalías estandarizadas tras el evento y la prueba de Mann-Kendall y la pendiente de Sen de las '
	                    'medias anuales antes y después de él.',
	'time_series_profile': 'Para cada paso de tiempo, la métrica temporal de las imágenes del paso en cada píxel y, sobre la '
	                       'región, el estadístico espacial de esos valores; después, para cada paso del año (cada mes, '
	                       'periodo de 16 días o día del calendario), la métrica entre los años de sus valores en los años '
	                       'del periodo (el perfil estacional), dibujada en el día del año mediano del paso.',
	'region_stats': 'La métrica temporal de las imágenes del periodo en cada píxel y sus estadísticos sobre la región.',
	'map_layer': 'La métrica temporal de las imágenes del periodo en cada píxel.',
	'trend_table': 'Para cada parte del año, su valor en cada año (el estadístico espacial de la métrica temporal) y la '
	               'tendencia de esos valores a lo largo de los años: prueba de Mann-Kendall (τ, Z y valor p; Prueba de '
	               'tendencia dice si está corregida por la autocorrelación de los valores anuales) y pendiente de Sen '
	               '(cambio por año).',
	'trend_table_zones': 'Para cada parte del año, el valor de cada zona de cada entidad en cada año (el estadístico espacial de '
	                     'la métrica temporal en los píxeles de la zona, los mismos todos los años) y su tendencia a lo largo '
	                     'de los años: prueba de Mann-Kendall (τ, Z y valor p; Prueba de tendencia dice si está corregida por '
	                     'la autocorrelación de los valores anuales) y pendiente de Sen (cambio por año). Si la tendencia '
	                     'cambia entre zonas: la misma prueba y pendiente de la diferencia entre cada par de zonas en cada '
	                     'año, con los valores p corregidos por el número de pares (Holm 1979). Que la tendencia sea '
	                     'significativa en una zona y no en otra no es prueba de una diferencia (Gelman y Stern 2006).',
	'trend_map': 'La tendencia calculada en cada píxel: prueba de Mann-Kendall (véase Prueba de tendencia) y pendiente de '
	             'Sen (cambio por año).',
	'compare_series': 'Para cada parte del año, la media de sus valores en los años de cada periodo, su '
	                  'desviación típica entre esos años y la diferencia entre ambas medias (otro periodo menos periodo de '
	                  'referencia).',
	'compare_map': 'En cada píxel, la métrica temporal del otro periodo menos la del periodo de referencia.',
	'anomalies': 'Para cada paso de tiempo, la métrica temporal de sus imágenes en cada píxel y, sobre la región, el '
	             'estadístico espacial de esos valores; después, la anomalía estandarizada (z) de cada paso: su valor menos '
	             'la media de la misma parte del año en los años del periodo de referencia, dividido por su desviación '
	             'típica; y los episodios, pasos consecutivos con |z| igual o mayor que el umbral y del mismo signo.',
	'download_image': 'La métrica temporal de las imágenes del periodo en cada píxel, en un GeoTIFF (float32, NoData '
	                  '-9999).',
	'rgb_map': 'El color verdadero de las imágenes de la variable: la métrica temporal de su reflectividad de la superficie '
	           'en el rojo, el verde y el azul en cada píxel (mediana, media y percentiles, banda a banda; máximo y mínimo, '
	           'los colores de la imagen donde la variable es más alta o más baja), en los mismos píxeles que la variable, '
	           'con las tres bandas estiradas juntas entre el mismo mínimo y máximo (Colores): por defecto, el percentil 2 '
	           'más bajo y el percentil 98 más alto de las bandas sobre la región (0 a 0,3 si no se calculan); los mapas de '
	           'las fechas de un resultado toman el rango de su primer color verdadero, para poder compararlos.',
	'download_rgb': 'El color verdadero de las imágenes de la variable: la métrica temporal de su reflectividad de la '
	                'superficie en el rojo, el verde y el azul en cada píxel (mediana, media y percentiles, banda a banda; '
	                'máximo y mínimo, los colores de la imagen donde la variable es más alta o más baja), en los mismos '
	                'píxeles que la variable, en un GeoTIFF con las bandas red, green y blue (reflectividad float32, NoData '
	                '-9999).',
	'download_trend': 'La tendencia calculada en cada píxel (prueba de Mann-Kendall, véase Prueba de tendencia, y pendiente '
	                  'de Sen, cambio por año), en un GeoTIFF con una banda por resultado (NoData -9999).',
	'download_comparison': 'En cada píxel, la métrica temporal del otro periodo menos la del periodo de referencia, en un '
	                       'GeoTIFF con las bandas difference, reference y other (NoData -9999).',
	'download_variables': 'Cada variable de la receta, con sus métricas, en un GeoTIFF por variable en mallas alineadas de la '
	                      'zona de estudio y, si la receta lo pide, de sus ecorregiones.',
	'burn_severity': 'dNBR: NBR del periodo anterior al incendio menos NBR del periodo posterior, con las clases de severidad '
	                 'del USGS (Key y Benson, 2006), con el NBR de las bandas B8A y B12 de Sentinel-2 (NIR y SWIR2 de '
	                 'Landsat). Superficie quemada: dNBR ≥ 0,1.',
	'timelapse': 'Una animación (un timelapse, como los de geemap): un fotograma por paso de tiempo, cada uno la métrica '
	             'temporal de las imágenes del paso en cada píxel, con la misma rampa de color en todos los fotogramas '
	             '(Colores) para poder compararlos, y con su fecha; los píxeles de la región sin datos en un paso van en gris '
	             'claro.',
	'area_by_class_landcover': 'La superficie real de cada píxel (ee.Image.pixelArea) sumada por clase del mapa de cubierta '
	                           f'del suelo sobre cada entidad{ZONAL}; % de la superficie con una clase (los píxeles sin datos '
	                           'no cuentan). Cada clase del mapa, con su cubierta general (la de las máscaras de cubierta del '
	                           'suelo).',
	'transect': 'La línea cortada en segmentos de la misma longitud, y la media del mapa de la variable (la métrica temporal '
	            'de las imágenes del periodo en cada píxel) y de la elevación (Copernicus DEM) en los píxeles que cruza cada '
	            'segmento (a menos de medio píxel de él), como los transectos de geemap.',
	'map_figure': 'La métrica temporal de las imágenes del periodo en cada píxel, en una figura para informes y artículos '
	              '(como los mapas de cartoee de geemap): el mapa de Earth Engine en coordenadas geográficas con una '
	              'cuadrícula de longitudes y latitudes, una barra de escala y una flecha del norte en su latitud media, su '
	              'rampa de color con su unidad y los créditos de los datos.',
	'region_stats_zones': 'La métrica temporal de las imágenes del periodo en cada píxel y sus estadísticos sobre cada zona de '
	                      'cada entidad: las clases de la variable de las zonas (su mapa en el mismo periodo, o una capa '
	                      f'fija) cortada en sus límites{ZONAL}.',
	'region_stats_class_zones': 'La métrica temporal de las imágenes del periodo en cada píxel (su valor, para una capa fija) y '
	                            'sus estadísticos sobre cada zona de cada entidad: cada clase de la capa categórica de las '
	                            'zonas (sus polígonos rasterizados al píxel del resultado; la clase mayoritaria en píxeles '
	                            f'más grandes){ZONAL}.',
	'region_stats_landcover_zones': 'La métrica temporal de las imágenes del periodo en cada píxel (su valor, para una capa '
	                                'fija) y sus estadísticos sobre cada zona de cada entidad: los píxeles de cada cubierta '
	                                'general del mapa de cubierta del suelo de las zonas (en píxeles más del doble de grandes '
	                                'que los del mapa, la más frecuente de cada píxel, así que un píxel puede mezclar '
	                                f'varias){ZONAL}.',
	'region_stats_categorical_zones': 'La clase de cada píxel de la capa categórica (su código, nunca interpolado ni '
	                                  'promediado) y la clase mayoritaria (moda) de sus píxeles sobre cada zona de cada '
	                                  'entidad (cada clase de una capa categórica, o una variable cortada en sus '
	                                  f'límites){ZONAL}.',
	'area_by_class_transitions': 'El par de clases de cada píxel (su clase del mapa de cubierta del suelo en el primer año y en '
	                             'el otro) y la superficie real de cada píxel sumada por par sobre cada entidad, como los '
	                             'diagramas de Sankey de cambio de cubierta de geemap; % de la superficie con una clase en los '
	                             'dos años. Sin cambios: la misma clase en los dos años. El diagrama une las clases por '
	                             'cubierta general.',
	'area_by_class_breaks': 'El mapa de la variable (la métrica temporal de las imágenes del periodo en cada píxel) cortado en '
	                        'los límites (un valor igual a un límite va a la clase de encima), y la superficie real de cada '
	                        'píxel sumada por clase sobre cada entidad; % de la superficie con valores.',
	'area_by_class_steps': 'El mapa de la variable en cada paso (la métrica temporal de las imágenes de cada año, temporada, mes o '
	                       '16 días en cada píxel) cortado en los límites, los mismos en todos los pasos (un valor igual a un límite '
	                       'va a la clase de encima), y la superficie real de cada píxel sumada por clase sobre cada entidad; % de la '
	                       'superficie con valores en el paso. Los píxeles sin datos no son de ninguna clase, así que las hectáreas de '
	                       'un paso con muchos son demasiado bajas: los pasos que ven menos de 0,8 de lo que ve el mejor, o pocos de sus días, y los '
	                       'incompletos, se marcan y se dejan fuera del primero, el más bajo, el más alto y el último. Por años, con 10 o más, la '
	                       'tendencia de las hectáreas de cada clase: la pendiente de Sen y la prueba de Mann-Kendall, y MK-AR1 por si cada año '
	                       'depende del anterior.',
	'area_by_class_trend': 'La tendencia en cada píxel (prueba de Mann-Kendall, véase Prueba de tendencia, y pendiente de Sen '
	                       'de los valores anuales) en tres clases: descenso significativo (valor p menor que alpha, o como mucho '
	                       'el umbral de la tasa de falsos descubrimientos, pendiente menor que 0), sin tendencia significativa y aumento significativo; la superficie real de cada píxel '
	                       'sumada por clase sobre cada entidad; % de la superficie con tendencia (2 años o más con datos).',
	'static': 'Una capa fija, sin fechas: su valor en cada píxel (sin periodo, métrica temporal ni filtros de píxel).',
	'categorical': 'Una capa fija categórica, sin fechas: la clase de cada píxel (su código), los polígonos del conjunto de datos '
	               'rasterizados al píxel del resultado (el ECO_ID del polígono de cada píxel, y el bioma a partir de él con la '
	               'tabla de clases) y, en píxeles más del doble de grandes que su píxel nominal, la clase mayoritaria (moda) '
	               'de sus píxeles; los códigos de clase nunca se interpolan ni se promedian (sin periodo, métrica temporal ni '
	               'filtros de píxel).',
	'region_stats_categorical': 'La clase de cada píxel de una capa categórica (su código) y, sobre la región, la clase '
	                            'mayoritaria (moda: la clase de la mayoría de sus píxeles), con el número de píxeles.',
	'area_by_class_classes': 'Las clases de una capa categórica (los polígonos del conjunto de datos rasterizados a su píxel '
	                         'nominal, sin la clase mayoritaria de píxeles más grandes) y la superficie real de cada píxel '
	                         f'sumada por clase sobre cada entidad{ZONAL}; las clases con superficie en alguna entidad; % de la '
	                         'superficie con una clase. Las ecorregiones, también por bioma.',
	'burn_severity_rbr': 'RBR (Relativized Burn Ratio, Parks et al., 2014): dNBR / (NBR antes + 1,001), con el NBR de las '
	                     'bandas B8A y B12 de Sentinel-2 (NIR y SWIR2 de Landsat), como Silva-Cardoza et al. (2022), sin '
	                     'corrección fenológica y sin el factor 1000 de los artículos. Un índice continuo, sin clases.',
	'burn_severity_rdnbr': 'RdNBR (dNBR relativo, Miller y Thode, 2007): dNBR / sqrt(|NBR antes|), con |NBR antes| de al menos '
	                       '0,001 (Howe et al., 2022), con el NBR de las bandas B8A y B12 de Sentinel-2 (NIR y SWIR2 de '
	                       'Landsat; bandas 2 y 7 de la reflectividad de la superficie diaria de MODIS), en la escala del dNBR, '
	                       'sin el factor 1000 del artículo (0,641 aquí es 641 allí) y sin su corrección (el dNBR de una zona '
	                       'sin quemar fuera del incendio), salvo que la dé una región de corrección (véase Corrección del '
	                       'dNBR). Clases de severidad del artículo (su tabla 4): ' + '; '.join(
	                           re.sub(r'^[^(]+(?= \()', lambda m: SEVERITY_CLASSES_ES.get(m[0], m[0]),
	                                  report.fire.class_label(c)).replace(' to ', ' a ').replace('.', ',')
	                           for c in report.fire.legend('RdNBR')) +
	                       f'. Superficie que cambió: RdNBR ≥ {report.fire.RDNBR_BURNED:g}'.replace('0.', '0,') +
	                       ' (severidad baja a alta). Las clases se calibraron con Landsat TM (30 m) y parcelas de campo de 14 '
	                       'incendios de la Sierra Nevada de California, la mayoría en bosques de coníferas y de robles '
	                       'perennifolios (también pinos piñoneros americanos y artemisa), con el índice compuesto de quema (CBI) '
	                       'medido en el campo un año después del incendio: el periodo posterior debería estar alrededor de un '
	                       'año después del incendio, en la misma estación que el periodo anterior. Con MODIS (500 m), los '
	                       'píxeles mixtos hacen el RdNBR menos extremo y sus clases aproximadas. Sin cambios no es sin quemar: '
	                       'un año después del incendio, la zona no se distinguía de como estaba antes.',
}
NBR_CHANGE = ('El NBR de Sentinel-2 es el de su infrarrojo cercano estrecho, B8A (865 nm, 20 m, como el NIR de Landsat OLI), y '
              'B12: hasta MonitorEO v0.3.127 usaba la banda ancha B8 (842 nm, 10 m), así que el {index} de Sentinel-2 de '
              'versiones anteriores no es comparable con este; los umbrales de las clases {classes} no cambian.')

TEXTS = {  # the fixed texts of the report
	'MonitorEO report': 'Informe de MonitorEO',
	'Sierra Nevada Global Change Observatory · University of Granada':
		'Observatorio de Cambio Global de Sierra Nevada · Universidad de Granada',
	report.PRINT_HINT: 'Para guardarlo como PDF, sin impresora: <b>Imprimir o guardar como PDF</b> y, como destino, '
	                   '<b>Guardar como PDF</b> (en Safari, el menú <b>PDF</b> en la parte inferior del cuadro de diálogo). '
	                   'Desactive «Encabezados y pies de página» en las opciones de impresión.',
	report.NO_INTERPRETATION: 'Este informe reúne los resultados de los cálculos y cómo se obtuvieron, sin interpretarlos. Su '
	                          'interpretación corresponde al personal técnico.',
	report.FROM_DATA: 'a partir de los datos que se nombran a continuación. Cada resultado repite después cómo se calculó, con '
	                  'sus referencias (al final) y el código para reproducirlo en Python.',
	'result': 'resultado', 'results': 'resultados', 'Question:': 'Pregunta:', 'References': 'Referencias',
	'computed in Google Earth Engine with the project': 'calculado en Google Earth Engine con el proyecto',
	'computed in Google Earth Engine with the shared account of MonitorEO':
		'calculado en Google Earth Engine con la cuenta compartida de MonitorEO',
	'with the project': 'con el proyecto', 'with the shared account of MonitorEO': 'con la cuenta compartida de MonitorEO',
	'The results were computed with MonitorEO in Google Earth Engine':
		'Los resultados se calcularon con MonitorEO en Google Earth Engine',
	'Data and methods': 'Datos y métodos', 'Annex: full tables': 'Anexo: tablas completas',
	'How to cite MonitorEO:': 'Cómo citar MonitorEO:', 'Made with MonitorEO': 'Hecho con MonitorEO', 'Manual:': 'Manual:',
	'Print or save as PDF': 'Imprimir o guardar como PDF', 'Files:': 'Archivos:',
	'What it is (manual of MonitorEO):': 'Qué es (manual de MonitorEO):',
	'To reproduce it in Python': 'Para reproducirlo en Python',
	'Table of {} episodes: in the annex (table {}, episodes).': 'Tabla de {} episodios: en el anexo (tabla {}, episodios).',
	'Table {}, episodes.': 'Tabla {}, episodios.', 'Table {}.': 'Tabla {}.',
	'Table of {} differences: in the annex (table {}, differences).':
		'Tabla de {} diferencias: en el anexo (tabla {}, diferencias).',
	'Table {}, differences.': 'Tabla {}, diferencias.',
	'Table of {} rows: in the annex (table {}).': 'Tabla de {} filas: en el anexo (tabla {}).',
	report.NO_CHANGE: 'Ningún píxel tiene un cambio así',
	report.FIRST_YEAR: 'primer año del cambio de cada píxel (banda year); sin color, sin cambio',
	report.FIRST_YEAR_OPEN: 'primer año del cambio de cada píxel (banda year); sin color, sin cambio; ≤: ese año o antes, no se vio '
	                        'el inicio del cambio',
	'share of the loss recovered on each pixel (band recovered_pct)':
		'parte de la pérdida recuperada en cada píxel (banda recovered_pct)',
}

# the names of the facts (report.item_facts) and the headers of the tables (report.TABLES): as in the page
LABELS = {
	'Date': 'Fecha', 'Season': 'Temporada', 'Value': 'Valor', 'Images': 'Imágenes', 'Valid pixels': 'Píxeles válidos', 'Pixels': 'Píxeles',
	'Start': 'Inicio', 'End': 'Fin', 'Steps': 'Pasos', 'Peak (z)': 'Pico (z)',
	'Intensity (sum of z)': 'Intensidad (suma de z)', 'Mean z': 'z media',
	'Valid observations per pixel with data': 'Observaciones válidas por píxel con datos',
	'Valid observations per pixel of the region': 'Observaciones válidas por píxel de la región', 'Coverage': 'Cobertura',
	'Reference mean': 'Media de referencia', 'Reference std. dev.': 'Desv. típica de referencia', 'Series': 'Serie',
	'Change': 'Cambio', 'S95': 'S95', 'Minimum effect': 'Efecto mínimo', 'Impact (%)': 'Impacto (%)',
	'Impact (MAD)': 'Impacto (MAD)', 'DIT (years)': 'DIT (años)', 'RRT (years)': 'RRT (años)',
	'RET (years)': 'RET (años)', 'Recovered (%)': 'Recuperado (%)', 'Step of the year': 'Paso del año',
	'Day of the year': 'Día del año', 'Unit': 'Unidad', 'Years': 'Años', "Sen's slope": 'Pendiente de Sen',
	"Kendall's τ": 'τ de Kendall', 'p-value': 'Valor p', 'p-value (MK-AR1)': 'Valor p (MK-AR1)', 'φ': 'φ', 'Significant': 'Significativa',
	'Other metric': 'Otra métrica', "Sen's slope with it": 'Pendiente de Sen con ella', 'p-value with it': 'Valor p con ella',
	'Changes about': 'Cambia hacia', "Sen's slope until then": 'Pendiente de Sen hasta entonces', 'p-value until then': 'Valor p hasta entonces',
	"Sen's slope since then": 'Pendiente de Sen desde entonces', 'p-value since then': 'Valor p desde entonces', 'Or a step in': 'O un escalón en',
	'Other zone': 'Otra zona', 'Other region': 'Otra región', 'Area (ha)': 'Superficie (ha)', "Sen's slope of the difference": 'Pendiente de Sen de la diferencia',
	'Holm-corrected p-value': 'Valor p corregido de Holm', 'Holm-corrected p-value (MK-AR1)': 'Valor p corregido de Holm (MK-AR1)', 'Significant difference': 'Diferencia significativa',
	'Reference period': 'Periodo de referencia', 'Other period': 'Otro periodo', 'Difference': 'Diferencia',
	'Std. dev. between years (reference)': 'Desv. típica entre años (referencia)',
	'Std. dev. between years (other)': 'Desv. típica entre años (otro)',
	'Years (reference)': 'Años (referencia)', 'Years (other)': 'Años (otro)',
	'Coverage (reference)': 'Cobertura (referencia)', 'Coverage (other)': 'Cobertura (otro)', 'Zone': 'Zona',
	'Majority class': 'Clase mayoritaria', 'Mean': 'Media', 'Median': 'Mediana', 'Std. dev.': 'Desv. típica',
	'Min.': 'Mín.', 'Max.': 'Máx.', 'File': 'Archivo', 'Discarded pixels': 'Píxeles descartados', 'Class': 'Clase',
	'Biome': 'Bioma', 'Land cover': 'Cubierta del suelo', 'From': 'De', 'To': 'A', 'Hectares': 'Hectáreas', 'Hectares without data': 'Hectáreas sin datos', '% without data': '% sin datos',
	'Hectares expected by chance': 'Hectáreas esperadas por azar', 'Expected by chance': 'Esperado por azar', 'Expected to be false': 'Falsas esperadas',
	'% of the area with classes': '% de la superficie con clases', 'Distance (m)': 'Distancia (m)',
	'Elevation (m)': 'Elevación (m)', 'Elevation': 'Elevación', 'Longitude': 'Longitud', 'Latitude': 'Latitud',
	'Severity class': 'Clase de severidad', 'dNBR from': 'dNBR desde', 'dNBR to': 'dNBR hasta',
	'RdNBR from': 'RdNBR desde', 'RdNBR to': 'RdNBR hasta', 'RBR mean': 'RBR medio', 'RBR median': 'Mediana del RBR',
	'RBR std. dev.': 'Desv. típica del RBR', 'RBR CV (%)': 'CV del RBR (%)',
	'RBR percentile 10': 'Percentil 10 del RBR', 'RBR percentile 90': 'Percentil 90 del RBR',
	'RBR minimum': 'RBR mínimo', 'RBR maximum': 'RBR máximo', 'Temporal metric': 'Métrica temporal',
	'Temporal aggregation': 'Agregación temporal', 'Spatial statistic': 'Estadístico espacial',
	'Statistic': 'Estadístico', 'Reference': 'Referencia', 'Episodes': 'Episodios',
	'Standardized anomaly': 'Anomalía estandarizada', 'Event': 'Evento', 'Areas': 'Zonas', 'Equilibrium': 'Equilibrio',
	'Direction': 'Dirección', 'Method': 'Método', 'Bands': 'Bandas', 'Between the years': 'Entre los años',
	'Chart': 'Gráfica', 'Classes': 'Clases', 'Zones': 'Zonas de análisis', 'Compared with': 'Comparado con',
	'Change of each pixel': 'Cambio de cada píxel', 'LandTrendr': 'LandTrendr', 'With a change': 'Con un cambio',
	'Abrupt (3 years at most)': 'Bruscos (3 años como mucho)', 'Gradual (more than 3 years)': 'Graduales (más de 3 años)',
	'Start not seen': 'Inicio no visto', 'Start not seen (ha)': 'Inicio no visto (ha)',
	'Year not known': 'Año no conocido', 'First year of the change': 'Primer año del cambio',
	'Abrupt, 3 years at most (ha)': 'Brusco, 3 años como mucho (ha)', 'Gradual, more than 3 years (ha)': 'Gradual, más de 3 años (ha)',
	'Control ring': 'Anillo de control', 'Other variable (right axis)': 'Otra variable (eje derecho)',
	'Discarded pixels (right axis)': 'Píxeles descartados (eje derecho)', 'Folders': 'Carpetas', 'Frames': 'Fotogramas',
	'Land cover map': 'Mapa de cubierta del suelo', 'Landsat 5 and 7 harmonized': 'Landsat 5 y 7 armonizados',
	'Line': 'Línea', 'Map view': 'Vista del mapa', 'Minimum coverage': 'Cobertura mínima', 'Common pixels': 'Píxeles comunes', 'Tide': 'Marea',
	'Offset of the dNBR': 'Corrección del dNBR', 'Perimeter of the burned area': 'Perímetro de la zona quemada',
	'Pixel size of the computation': 'Tamaño de píxel del cálculo',
	'RdNBR, median (percentiles 10 to 90)': 'RdNBR, mediana (percentiles 10 a 90)', 'References': 'Referencias',
	'Significant if': 'Significativo si', 'Topographic correction': 'Corrección topográfica',
	'Years with data of each pixel': 'Años con datos de cada píxel', 'Trend test': 'Prueba de tendencia', 'Variables': 'Variables', 'Study area': 'Zona de estudio',
	'Before the fire': 'Antes del incendio', 'After the fire': 'Después del incendio',
	'Burned area': 'Superficie quemada', 'Changed': 'Superficie que cambió',
	'Grid of the study area': 'Malla de la zona de estudio', 'Grid of the ecoregions': 'Malla de las ecorregiones',
	'Mode': 'Moda', 'Sum': 'Suma', 'Count': 'Número', 'Minimum': 'Mínimo', 'Maximum': 'Máximo',
	'Standard deviation': 'Desviación típica', 'Coefficient of variation (%)': 'Coeficiente de variación (%)',
	'Snow cover days': 'Días con nieve', 'Snow melt-out day': 'Día del deshielo', 'Region': 'Región',
	'Variable': 'Variable', 'Sensor': 'Sensor', 'Period': 'Periodo', 'Step': 'Paso',
	'Part of the year': 'Parte del año', 'Pixels of the region': 'Píxeles de la región',
	'Classes of the land cover map': 'Clases del mapa de usos del suelo', 'Data': 'Datos',
	'Data source': 'Fuente de los datos', 'Warnings': 'Avisos', 'Colours': 'Colores', 'Landsat 7': 'Landsat 7',
	'Pixels without data': 'Píxeles sin datos',
	'Base map': 'Mapa base', 'Download': 'Descargar', 'GeoTIFF': 'GeoTIFF', 'CV (%)': 'CV (%)', 'z': 'z', 'p': 'p',
}
CELLS = {**{c['key']: c['es'].lower() for c in landcover.classes()}, 'year': 'año', **dict(zip(MONTHS, MONTHS_ES)), **SEVERITY_CLASSES_ES, 'yes': 'sí', 'no': 'no', 'Year': 'Año',
         'dimensionless': 'adimensional', 'decrease': 'descenso', 'increase': 'aumento', 'affected': 'afectada',
         'difference': 'diferencia', 'significant decrease': 'descenso significativo',
         'significant increase': 'aumento significativo', 'no significant trend': 'sin tendencia significativa',
         'mean': 'media', 'median': 'mediana', 'clouds': 'nubes', 'water': 'agua', 'snow': 'nieve', 'aerosols': 'aerosoles'}  # those that are only this text
RING_NAMES = {'affected': 'afectada', 'affected - control': 'afectada - control'}  # the regions of a control ring
CELLS.update({c['en']: c['es'] for c in landcover.classes()})
STATS = {'mean': 'media', 'median': 'mediana', 'minimum': 'mínimo', 'maximum': 'máximo',
         'standard deviation': 'desviación típica', 'coefficient of variation (%)': 'coeficiente de variación (%)',
         'sum': 'suma', 'count': 'número', 'mode': 'moda', 'snow cover days': 'días con nieve',
         'snow melt-out day': 'día del deshielo'}
STAT = '(' + '|'.join(re.escape(s) for s in sorted(STATS, key=len, reverse=True)) + r'|percentile [\d.]+)'
EACH = {'year': 'cada año', 'month': 'cada mes', '16-day period': 'cada periodo de 16 días', 'the period': 'el periodo'}


def stat(s):
	"""The statistic S of report._stat in Spanish: 'median', 'mediana'; 'percentile 90', 'percentil 90'."""
	return STATS.get(s) or s.replace('percentile', 'percentil')


def dates(text):
	"""TEXT with the months of its dates and seasons (publish.period_text and season_text) in Spanish."""
	long, short = '|'.join(MONTHS), '|'.join(MONTHS_SHORT['en'])
	text = re.sub(rf'\((\d+) ({long}) to (\d+) ({long})\)', lambda m: f'({m[1]} de {CELLS[m[2]]} a {m[3]} de {CELLS[m[4]]})', text)
	text = re.sub(rf'\(({long}) to ({long})\)', lambda m: f'({CELLS[m[1]]} a {CELLS[m[2]]})', text)
	text = re.sub(rf'\(({long})\)', lambda m: f'({CELLS[m[1]]})', text)  # the season of a whole month
	return re.sub(rf'\b(\d+) ({short}) (\d{{4}})\b',
	              lambda m: f"{m[1]} {MONTHS_SHORT['es'][MONTHS_SHORT['en'].index(m[2])]} {m[3]}", text)


# how the classes of each land cover map go to the broad ones (landcover.maps: crosswalk)
CROSSWALKS = {
	'as Venter et al. (2022): bare / sparse vegetation and moss and lichen are bare ground; herbaceous wetland and mangroves, '
	'wetlands': 'como Venter et al. (2022): la vegetación escasa o ausente y los musgos y líquenes son suelo desnudo; los humedales '
	            'herbáceos y los manglares, humedales',
	'its own classes, those of the masks (Brown et al., 2022)': 'sus propias clases, las de las máscaras (Brown et al., 2022)',
	'as the correspondence of the CORINE classes and the ecosystem types of MAES (BISE, 2023): urban, built-up; cropland; '
	'grassland; woodland and forest (also 324, transitional woodland-shrub), trees; heathland and shrub, shrubland; sparsely '
	'vegetated areas, bare ground, but the glaciers (335), snow and ice; wetlands, and the maritime wetlands (421 to 423), as '
	'CORINE classes them, wetlands; rivers, lakes, lagoons, estuaries and the sea, water':
		'como la correspondencia entre las clases de CORINE y los tipos de ecosistemas de MAES (BISE, 2023): urbano, urbano y '
		'artificial; cultivos; pastizal; bosques (también 324, matorral boscoso de transición), árboles; landas y matorrales, '
		'matorral; zonas con vegetación escasa, suelo desnudo, salvo los glaciares (335), nieve y hielo; humedales, y los humedales '
		'marítimos (421 a 423), como los clasifica CORINE, humedales; ríos, lagos, lagunas, estuarios y el mar, agua',
	'by the definitions of the IGBP classes: the forests and the woody savannas (tree cover over 30 %), trees; the savannas (10 '
	'to 30 % trees) and the grasslands, grassland; the mosaics of cropland and natural vegetation, cropland':
		'según las definiciones de las clases del IGBP: los bosques y las sabanas arboladas (cobertura arbórea de más del 30 %), '
		'árboles; las sabanas (10 a 30 % de árboles) y los pastizales, pastizal; los mosaicos de cultivos y vegetación natural, '
		'cultivos',
}

# the texts of the facts: {label: [(pattern, Spanish)]}, applied in their order to the whole text
_ONLY_SIGNIFICANT = [
	(r'^only those with a significant trend', 'solo aquellos con una tendencia significativa'),
	(r"^only those whose other period differs from the years of the reference \(Student's t\)",
	 'solo aquellos cuyo otro periodo difiere de los años de la referencia (t de Student)'),
	(r'at the false discovery rate q = (\S+) of Benjamini-Hochberg', r'con la tasa de falsos descubrimientos q = \1 de Benjamini-Hochberg'),
	(r'\((\S+) of (\S+) pixels\)', r'(\1 de \2 píxeles)'), (r', no significant pixel', ', ningún píxel significativo'),
	(r'the smallest q that keeps pixels is', 'el menor q que deja píxeles es'),
	(r'^(\S+) with metrics; recovered \(an RRT\) not known$', r'\1 con métricas; recuperados (con RRT): no se sabe'),
	(r'^(\S+) with metrics; recovered \(an RRT\)', r'\1 con métricas; recuperados (con RRT)')]
_COVERS = {c['en'].lower(): c['es'].lower() for c in landcover.classes()}  # the broad land covers, as landcover.text writes them
_WHERE = [
	(r'^only where ', 'solo donde '), (r'\bthe land cover is not ', 'la cubierta del suelo no es '),
	(r'\bthe land cover is ', 'la cubierta del suelo es '),
	(STAT + r' of each (year|month|16-day period), ' + STAT + ' between the years',
	 lambda m: f'{stat(m[1])} de {EACH[m[2]]}, {stat(m[3])} entre los años'),
	(STAT + ' of the period', lambda m: f'{stat(m[1])} del periodo'),
	(r'(?<=\d) and (?=≤)', ' y '), (r'(?<=\d) or (?=≤)', ' o '),
	*[(rf'\b{re.escape(en)}\b', es) for en, es in _COVERS.items()],
	# (not the or of the name of a class of a map: 121 Industrial or commercial units)
	(r'(?<=[a-zó\x00]) or (?=(?!commercial units)[a-zá\x00]|\d+ )', ' o '), (r'\) is not ', ') no es '), (r'\) is ', ') es ')]
_FILTERS = [
	(r' \(not the water, which (.+?) measures\)',
	 lambda m: f" (sin quitar el agua, que es lo que mide {'la' if m[1].startswith('Chl') else 'el'} {m[1]})"),
	(r'; the land \(an NDWI of 0 or less\) has no data', '; la tierra (un NDWI de 0 o menos) no tiene datos'),
	(r'^none \(the data keep only their own mask: the pixel filters of MonitorEO are for the variables of its catalog\)$',
	 'ninguno (los datos conservan solo su propia máscara: los filtros de píxel de MonitorEO son para las variables de su catálogo)'),
	(r'^none$', 'ninguno'), (r'\bsnow by its NDSI \(green, SWIR1\) of (\S+) or more', r'nieve por su NDSI (verde, SWIR1) de \1 o más'),
	(r'\bview zenith angle over', 'ángulo cenital de observación de más de'),
	(r'\bsaturated pixels\b', 'píxeles saturados'),
	(r'permanent water \(JRC Global Surface Water, water in at least (\S+) % of the observations\)',
	 r'agua permanente (JRC Global Surface Water, agua en al menos el \1 % de las observaciones)'),
	(r'\bclouds\b', 'nubes'), (r'\bwater\b', 'agua'), (r'\bsnow\b', 'nieve'), (r'\baerosols\b', 'aerosoles')]
RULES = {
	'Elevation': [(r'^0 m in the whole line \(the sea\): left out of the table and the chart$',
	               '0 m en toda la línea (el mar): fuera de la tabla y de la gráfica')],
	'Sensor': [(r', pixel of (\S+) m, collection ', r', píxel de \1 m, colección ')],
	'Other variable (right axis)': [
		(r', pixel of (\S+) m, collection ', r', píxel de \1 m, colección '),
		(r'; the same region, period, step, metrics and pixel filters chosen, as they apply to it \(see Discarded pixels\)',
		 '; la misma región, periodo, paso, métricas y filtros de píxel elegidos, según le corresponden (véase Píxeles descartados)')],
	'Data': [
		(r'^Earth Engine image collection ', 'Colección de imágenes de Earth Engine '), (r'^Earth Engine image ', 'Imagen de Earth Engine '),
		(r'\bthe (sum|mean) of the bands (.+?) and (\S+?)(?=[,;]| on|$)', lambda m: f'la {STATS[m[1]]} de las bandas {m[2]} y {m[3]}'),
		(r', band ', ', banda '), (r' on each pixel', ' en cada píxel'), (r', its slope', ', su pendiente'), (r', its aspect', ', su orientación'),
		(r'; values × ', '; valores × '), (r' \(each band, before the (sum|mean)\)', lambda m: f' (cada banda, antes de la {STATS[m[1]]})'),
		(r'; unit not given', '; unidad no indicada'), (r'; dimensionless', '; adimensional'), (r'; unit ', '; unidad '),
		(r'class codes \(categorical: true\): .*$', 'códigos de clase (categorical: true): vecino más próximo, nunca interpolados, y en '
		 'píxeles más del doble de grandes que el suyo, la clase mayoritaria (moda) de sus píxeles; sin escala, desplazamiento, '
		 'unidad, relieve ni band_reducer')],
	'Classes of the land cover map': [(r'(^|\| )kept, of ', r'\1las que se quedan, de '),
	                                  (r'(^|\| )left out, of ', r'\1las que se quitan, de ')],
	'Pixels of the region': _WHERE, 'Pixels': _ONLY_SIGNIFICANT, 'Discarded pixels': _FILTERS,
	'Discarded pixels (right axis)': _FILTERS,
	'Step': [(r'^(daily|monthly|annual|16-day)$', lambda m: {'daily': 'diario'}.get(m[1]) or STEPS_ES[m[1]])],
	'Part of the year': [(r'^(\w+)$', lambda m: CELLS.get(m[1], m[1])), (r'^16-day period ', 'periodo de 16 días ')],
	'Temporal metric': [('^' + STAT + '$', lambda m: stat(m[1]))],
	'Temporal aggregation': [
		('^' + STAT + r' of each (year|month|16-day period) and, between the years, ' + STAT + r' \(interannual value\)$',
		 lambda m: f'{stat(m[1])} de {EACH[m[2]]} y, entre los años, {stat(m[3])} (valor interanual)'),
		(r'^each year from its monthly anomalies \(each month against its mean over the years\), every month weighing the same$',
		 'cada año a partir de sus anomalías mensuales (cada mes frente a su media a lo largo de los años), con el mismo peso para '
		 'todos los meses')],
	'Spatial statistic': [
		(r'^mean of the pixels \(the default; median, percentiles\.\.\. with stat\)$',
		 'media de los píxeles (por defecto; mediana, percentiles... con stat)'),
		('^' + STAT + ' of the pixels$', lambda m: f'{stat(m[1])} de los píxeles')],
	'Statistic': [(r'^the majority class \(mode\) of the pixels of each feature', 'la clase mayoritaria (moda) de los píxeles de cada entidad'),
	              (r' and zone$', ' y zona')],
	'Control ring': [
		(r'^from (\S+) to (\S+) m of the affected area', r'de \1 a \2 m de la zona afectada'),
		(r'; its pixels and those of the affected area with ', '; sus píxeles y los de la zona afectada con '),
		(r' \(percentiles 5 and 95 in the affected area\)', ' (percentiles 5 y 95 en la zona afectada)'),
		(r'; (\S+) pixels of ', r'; \1 píxeles de '), (r'(?<=\d) to (?=-?\d)', ' a '),
		(r'; without (\d+) other fires? of EFFIS', r'; sin otros incendios de EFFIS: \1')],
	'Method': [
		(r'^on each pixel, the annual series .*\(median ± MAD of the (\S+) years before the event\).*$',
		 r'en cada píxel, la serie anual (la métrica temporal de cada año, dentro de la estación), con sus años sin datos rellenados '
		 r'por interpolación lineal, y las métricas de Marcos et al. (2023) de una serie anual: la referencia (mediana ± MAD de los \1 '
		 r'años anteriores al evento), el impacto del año siguiente, la tendencia como mediana móvil de 3 años, DIT, RRT, RET y la '
		 r'parte recuperada'),
		(r'^LandTrendr on each pixel: straight segments .*$', 'LandTrendr en cada píxel: segmentos rectos ajustados al valor de cada '
		 'año, unidos en vértices; un cambio es un segmento, y empieza el año siguiente a su vértice')],
	'Change of each pixel': [
		(r'^the greatest decrease', 'el mayor descenso'), (r'^the greatest increase', 'el mayor aumento'),
		(r'^the fastest decrease', 'el descenso más rápido'), (r'^the fastest increase', 'el aumento más rápido'),
		(r'^the newest decrease', 'el descenso más reciente'), (r'^the newest increase', 'el aumento más reciente'),
		(r'at least (\S+) in the unit of the variable', r'al menos \1 en la unidad de la variable'),
		(r'(\d+) years at most', r'\1 años como mucho'), (r'(\d+) year at most', r'\1 año como mucho'),
		(r'started from (\d+) to (\d+)', r'empezado de \1 a \2'), (r'started in (\d+)', r'empezado en \1')],
	'LandTrendr': [(r'^at most (\d+) segments, p-value (\S+) at most, recovery threshold (\S+)$',
	                r'\1 segmentos como mucho, valor p de \2 como mucho, umbral de recuperación \3')],
	'With a change': [(r' of the pixels with a model$', ' de los píxeles con modelo'), (r'(\d) pixels', r'\1 píxeles')],
	'Abrupt (3 years at most)': [(r', most from ', '; la mayoría, de '), (r'(\d) pixels', r'\1 píxeles')],
	'Gradual (more than 3 years)': [(r', most from ', '; la mayoría, de '), (r'(\d) pixels', r'\1 píxeles')],
	'Start not seen': [(r', from the first year with data of their pixels \(≤: that year or before\); they may have lasted longer$',
	                    ', desde el primer año con datos de sus píxeles (≤: ese año o antes); pueden haber durado más'),
	                   (r'(\d) pixels', r'\1 píxeles')],
	'Year not known': [(r' changed in a gap of the images: a year such as (\S+) is any of them \(bands year and year_latest\)$',
	                    r' cambiaron en un hueco de las imágenes: un año como \1 es cualquiera de ellos (bandas «year» y «year_latest»)'),
	                   (r'(\d) pixels', r'\1 píxeles')],
	'Reference': [
		(r': mean and standard deviation of each part of the year in its years \(at least (\S+)\); the series starts with it, on (\S+)$',
		 r': media y desviación típica de cada parte del año en sus años (al menos \1); la serie empieza con ella, el \2'),
		(r': mean and standard deviation of each part of the year in its years \(at least (\S+)\)$',
		 r': media y desviación típica de cada parte del año en sus años (al menos \1)'),
		(r'^median ± MAD of the deseasonalized series in the (\S+) years before the event$',
		 r'mediana ± MAD de la serie desestacionalizada en los \1 años anteriores al evento')],
	'Episodes': [(r'^consecutive steps with \|z\| ≥ (\S+) of the same sign$', r'pasos consecutivos con |z| ≥ \1 del mismo signo')],
	'Standardized anomaly': [
		(r'^z = .*least-squares line.*$', 'z = (la métrica temporal de cada año del otro periodo, su media, menos la predicción para su año '
		 'medio de la recta de mínimos cuadrados de las de los años del periodo de referencia) / la desviación típica residual alrededor '
		 'de esa recta (n - 2 grados de libertad); sin la tendencia de la referencia, que se extrapola al otro periodo'),
		(r'^z = .*$', 'z = (la métrica temporal de cada año del otro periodo, su media, menos la media de las de los años del periodo de '
		 'referencia) / su desviación típica entre años (muestral); sin valor donde es 0')],
	'Areas': [
		(r'^(\d+) pairs, affected and control \(and their difference\): ', r'\1 pares, afectada y control (y su diferencia): '),
		(r'^affected affected(?=, control |$)', 'afectada'), (r'^afectada, control control(?= |$)', 'afectada y control'),  # of a ring
		(r'^affected ', 'afectada '), (r' \(and their difference\)$', ' (y su diferencia)')],
	'Equilibrium': [(r'^yearly medians that change less than (\S+)% \(less than 1 MAD in the difference\)$',
	                 r'medianas anuales que cambian menos del \1 % (menos de 1 MAD en la diferencia)')],
	'Direction': [(r'^decrease, given$', 'descenso, dada'), (r'^increase, given$', 'aumento, dada'),
	              (r'^that of the median of the first year after the event$', 'la de la mediana del primer año tras el evento')],
	'Between the years': [
		('^' + STAT + ' of the values of ', lambda m: f'{stat(m[1])} de los valores de '),
		(r'each month \(1-12\)', 'cada mes (1-12)'), (r'each calendar day', 'cada día del calendario'),
		(r'each 16-day period from 1 January \(or from the first day of the season\)',
		 'cada periodo de 16 días desde el 1 de enero (o desde el primer día de la estación)'),
		(r' in the years of the period \(n_years: the years with a value\)$', ' en los años del periodo (n_years: los años con valor)')],
	'Chart': [
		(r'^a line per variable over the days of the year \(', 'una línea por variable a lo largo de los días del año ('),
		(r'each month at the median day of the year of its first day in the years', 'cada mes en el día del año mediano de su primer día en los años'),
		(r'each 16-day period at the day of its first day in a common year', 'cada periodo de 16 días en el día de su primer día en un año no bisiesto'),
		(r'each calendar day at its day in a leap year', 'cada día del calendario en su día en un año bisiesto'),
		(r' on the left axis', ' en el eje izquierdo'), (r' on the right axis', ' en el eje derecho'), (r' on the y axis', ' en el eje y'),
		(r'\(from the data\)', '(de los datos)'), (r'(?<=\d) to (?=-?[\d.]+\))(?!1 day)', ' a '),
		(r'^a line per year over the days of the year \(that of the first day of each step\)$',
		 'una línea por año a lo largo de los días del año (el del primer día de cada paso)'),
		(r'^a bar per step', 'una barra por paso'),
		(r' \(each day with images: the share of its clear pixels with snow, 0 to 1 day\)$',
		 ' (cada día con imágenes: la parte de sus píxeles despejados con nieve, de 0 a 1 día)')],
	'Images': [(r'^only those taken between (\S+) h and (\S+) h of local solar time .*$',
	            r'solo las tomadas entre las \1 h y las \2 h de hora solar local (la hora de la imagen más la longitud del centro de su tesela / 15)')],
	'Topographic correction': [
		(r'^SCS\+C \(Soenen et al\. 2005\) of the surface reflectance, with the slope and aspect of the SRTM (\(.+?\)) and the sun of each '
		 r'scene, on slopes of at least (\S+) degrees lit by the sun; C of each band and scene fitted in the study area and (\S+) km around it$',
		 r'SCS+C (Soenen et al. 2005) de la reflectividad de la superficie, con la pendiente y la orientación del SRTM \1 y el sol de cada '
		 r'escena, en laderas de al menos \2 grados iluminadas por el sol; C de cada banda y escena, ajustada en la zona de estudio y \3 km '
		 r'a su alrededor')],
	'Landsat 5 and 7 harmonized': [
		(r'^the surface reflectance of Landsat 5 \(TM\) and 7 \(ETM\+\) transformed to that of Landsat 8 and 9 \(OLI\) with the functions that '
		 r'MonitorEO fitted on Collection 2 Level-2 ', 'la reflectividad de la superficie de Landsat 5 (TM) y 7 (ETM+) transformada a la de '
		 'Landsat 8 y 9 (OLI) con las funciones que MonitorEO ajustó sobre la Collection 2 Level-2 '),
		(r'reduced major axis \(RMA\) of each band on (\d+) pairs of ETM\+ and OLI (\(.+?\)) and (\d+) of TM and ETM\+ (\(.+?\)) of the '
		 r'same ground sensed one day apart where the swaths of adjacent paths overlap \(the method of Roy et al\. 2016\), at (\d+) and '
		 r'(\d+) random points of the 14 biomes of RESOLVE weighted by their land area; TM to OLI is TM to ETM\+ and then ETM\+ to OLI',
		 r'eje mayor reducido (RMA) de cada banda con \1 pares de ETM+ y OLI \2 y \3 de TM y ETM+ \4 del mismo terreno observado con un '
		 r'día de diferencia donde se solapan las franjas de órbitas contiguas (el método de Roy et al. 2016), en \5 y \6 puntos '
		 r'aleatorios de los 14 biomas de RESOLVE ponderados por su superficie terrestre; de TM a OLI es de TM a ETM+ y después de ETM+ '
		 r'a OLI'),
		(r'(?<=[a-z\d]), (?=-?\d\.\d{4} \+)', '; '), (r'; (?=TM: OLI)', '. '), (r' x (?=blue|green|red|nir|swir)', ' × '),
		(r'\bblue\b', 'azul'), (r'\bgreen\b', 'verde'), (r'\bred\b', 'rojo')],
	'Landsat 7': [
		(r'^the images of Landsat 7 of (\S+) to (\S+), between Landsat 5 and Landsat 8, too, after the failure of its scan line corrector ',
		 r'también las imágenes de Landsat 7 del \1 al \2, entre Landsat 5 y Landsat 8, tras el fallo de su corrector de líneas de barrido '),
		(r'^the images of Landsat 7 after the failure of its scan line corrector (\(.+?\)) too',
		 r'también las imágenes de Landsat 7 posteriores al fallo de su corrector de líneas de barrido \1'),
		(r', with stripes without data \(about (\S+) % of each scene\)', r', con franjas sin datos (alrededor del \1 % de cada escena)'),
		(r', only in no step, as there is none that Landsat 5, 8 and 9 see on less than (\S+)% of the region$',
		 r', en ningún paso, pues no hay ninguno que Landsat 5, 8 y 9 vean en menos del \1 % de la región'),
		(r', only in the steps that Landsat 5, 8 and 9 see on less than (\S+)% of the region$',
		 r', solo en los pasos que Landsat 5, 8 y 9 ven en menos del \1 % de la región'),
		(r', only in (.+), the steps that Landsat 5, 8 and 9 see on less than (\S+)% of the region$',
		 lambda m: f", solo en {m[1].replace(' to ', ' a ')}, los pasos que Landsat 5, 8 y 9 ven en menos del {m[2]} % de la región")],
	'Minimum coverage': [(r'^steps without value where the valid pixels are less than (\S+) of the pixels of the region$',
	                      r'pasos sin valor donde los píxeles válidos son menos de \1 de los píxeles de la región'),
	                     (r'^every step kept, whatever the part of the region that it sees$',
	                      'todos los pasos, sea cual sea la parte de la región que ven'),
	                     (r'^steps left out where the valid pixels are less than (\S+) of those of the best step of the region$',
	                      r'sin los pasos cuyos píxeles válidos son menos de \1 de los del mejor paso de la región')],
	'Tide': [(r'^the cycle of 14\.77 days of the main lunar tide \(M2\), fitted to the daily values with the year and the season, taken out of '
	          r'the yearly values in (\d+) of the (\d+) regions; from the images that see at least (\S+) of what the best one sees, (\d+) a year at least$',
	          r'el ciclo de 14,77 días de la marea lunar principal (M2), ajustado a los valores diarios junto con el año y la estación, quitado de '
	          r'los valores anuales en \1 de las \2 regiones; con las imágenes que ven al menos \3 de lo que ve la mejor, al menos \4 al año')],
	'Common pixels': [(r'^each pixel minus its own mean of the reference \(of all the years, in the trends\) before averaging the '
	                   r'region, plus the mean of the region$',
	                   'cada píxel menos su propia media de la referencia (de todos los años, en las tendencias) antes de '
	                   'promediar la región, más la media de la región')],
	'Years with data of each pixel': [
		(r'^at least (\d+)', r'al menos \1'), (r'(\S+) of the (\S+) pixels with data', r'\1 de los \2 píxeles con datos'),
		(r' under random points of the region', ' en puntos aleatorios de la región'),
		(r' have fewer and are left out$', ' tienen menos y quedan fuera')],
	'Trend test': [
		(r'corrected for the first-order autocorrelation of the years', 'corregida por la autocorrelación de primer orden de los años'),
		(r': its Z divided .*$', ': su Z dividida por la raíz cuadrada de n/n*, de la autocorrelación de retardo 1 de los valores anuales sin su '
		 'tendencia'),
		(r'modified by Hamed and Rao \(1998\)', 'modificada por Hamed y Rao (1998)'),
		(r'with trend-free pre-whitening \(Yue et al\. 2002\)', 'con preblanqueo sin tendencia (Yue et al. 2002)'),
		(r': the variance of S corrected .*$', ': la varianza de S corregida por la autocorrelación de los rangos de los valores anuales sin su '
		 'tendencia (retardos significativos)'),
		(r': on the yearly values without .*$', ': sobre los valores anuales sin la autocorrelación de retardo 1 de sus valores sin tendencia, a los '
		 'que se vuelve a sumar la tendencia (un año menos); pendiente de Sen de los valores anuales')],
	'Offset of the dNBR': [
		(r', the median dNBR of the offset region \(', ', el dNBR mediano de la región de corrección ('),
		(r'\), subtracted from the dNBR before its classes and indices \(Miller & Thode 2007; Parks et al\. 2014\)$',
		 '), restado del dNBR antes de sus clases e índices (Miller y Thode 2007; Parks et al. 2014)')],
	'Perimeter of the burned area': [
		(r'^polygons of the pixels with ', 'polígonos de los píxeles con '), (r'^polygons of the burned pixels', 'polígonos de los píxeles quemados'),
		(r', without the patches of less than (\S+) ha and with the unburned islands of less than (\S+) ha filled',
		 r', sin las manchas de menos de \1 ha y con las islas sin quemar de menos de \2 ha rellenadas'),
		(r' ha in (\S+) patches', r' ha en \1 manchas'), (r'; only ', '; solo '),
		(r'the patch of the point', 'la mancha del punto'), (r'the largest patch', 'la mancha más grande')],
	'RdNBR, median (percentiles 10 to 90)': [(r'(?<=\d) to (?=-?\d)', ' a ')],
	'GeoTIFF': [(r' pixels of ', ' píxeles de '), (r' \(the data, of (\S+) m\)', r' (los datos, de \1 m)'), (r', in ', ', en ')],
	'Classes': [
		(r'^(\S+) in the map: ', r'\1 en el mapa: '), (r'; and (\S+) more$', r'; y \1 más'), (r'^cut at ', 'cortada en '),
		(r' \(a value equal to a break goes to the class above it\)$', ' (un valor igual a un límite va a la clase de encima)'),
		(r'^significant decrease, no significant trend and significant increase', 'descenso significativo, sin tendencia significativa y aumento significativo'),
		(r'at the false discovery rate q = (\S+) of Benjamini-Hochberg', r'con la tasa de falsos descubrimientos q = \1 de Benjamini-Hochberg'),
		(r'^those of the map, each with its broad land cover', 'las del mapa, cada una con su cubierta general'),
		*[(re.escape(en), es) for en, es in CROSSWALKS.items()],
		(r'(?<=\d), (?=-?\d)', '; ')],
	'Data source': [(r'^.+$', lambda m: warnings_es._data(m[0]))],  # «A, B y C (title)»
	'Zones': [
		(r': each broad land cover a zone, those with pixels in each feature$', ': cada cubierta general, una zona; las que tienen píxeles en cada entidad'),
		(r': each class a zone', ': cada clase, una zona'), (r', those with pixels in each feature$', '; las que tienen píxeles en cada entidad'),
		(r' \(only ([^()]+)\)$', lambda m: f" (solo {', '.join(_COVERS.get(k, k) for k in m[1].split(', '))})"),
		(r', cut at ', ', cortadas en '), (r'^land covers of ', 'usos del suelo de '),
		(r'^(.+?) bands(?=,)', r'franjas de \1'), (r'^(.+?) classes(?=[:,])', r'clases de \1'), (r'(?<=\d), (?=-?\d)', '; '),
		(r'\b(mean|median|sum) of (?=\d)', lambda m: f'{stat(m[1])} de ')],
	'Line': [(r' points; segments of ', ' puntos; segmentos de '), (r' km; segments of ', ' km; segmentos de ')],
	'Frames': [(r' per second', ' por segundo'), (r'; (\S+) without images \(grey\)', r'; \1 sin imágenes (gris)')],
	'Land cover map': [(r', pixel of (\S+) m, ', r', píxel de \1 m, ')],
	'Changed': [(r' ha; unchanged ', ' ha; sin cambios ')],
	'Map view': [(r'^longitude (\S+) to (\S+), latitude (\S+) to (\S+)$', r'longitud \1 a \2, latitud \3 a \4')],
	'Grid of the study area': [(r' pixels of ', ' píxeles de '), (r' MB per variable', ' MB por variable')],
	'Variables': [(r' \(fixed image\)', ' (imagen fija)'), (r': ((?:' + STAT + r'(?:, )?)+)(?=;|$)',
	                                                         lambda m: ': ' + ', '.join(stat(s) for s in m[1].split(', ')))],
	'Download': [(r'^only the plan: nothing has been downloaded$', 'solo el plan: no se ha descargado nada'), (r'^complete$', 'completa'),
	             (r'^pending: (\d+) exports to Google Drive running$', r'pendiente: exportaciones a Google Drive en marcha: \1')],
	'References': [(r' \(at the end\)$', ' (al final)')],
}
RULES['Grid of the ecoregions'] = RULES['Grid of the study area']
NAMED = ('Burned area', 'Hectares without data', 'Changed area', 'Changed', 'Changed between consecutive maps', 'Perimeter of the burned area', 'RdNBR, median (percentiles 10 to 90)')  # with the
# names of their regions
N = r'[-−]?\d[\d,]*(?:\.\d+)?(?:e[-+]?\d+)?'  # a number of report._num
NUMBERS = ('Region', 'Variables', 'Other variable (right axis)', 'Study area', 'Variable', 'Data', 'Data source', 'Sensor', 'Period', 'Bands', 'Folders', 'Event', 'Areas', 'References',
           'Base map', 'Method', 'Warnings')  # facts whose points are not (all) those of a decimal number, or already done
# the words of report.region_text in Spanish, also for the titles of the page of the assistant (the names of the places
# stay as they are)
REGION_ES = [(re.compile(a), b) for a, b in (
	(r'^Rectangle of longitude (\S+) to (\S+) and latitude (\S+) to (\S+)$', r'Rectángulo de longitud \1 a \2 y latitud \3 a \4'),
	# a box, or several, after their names: «Casa de Campo: rectangle of...»
	(r': rectangle of longitude (\S+) to (\S+) and latitude (\S+) to ([-\d.]+)(?=; |$)', r': rectángulo de longitud \1 a \2 y latitud \3 a \4'),
	(r'^Pixel at (.+)$', r'Píxel en \1'), (r'^Circle of (\S+) m radius at (.+)$', lambda m: f'Círculo de {number(m[1])} m de radio en {m[2]}'),
	(r': pixel at (?=[-\d.]+, [-\d.]+ \(lat\.)', ': píxel en '), (r': circle of (\S+) m radius at ', lambda m: f': círculo de {number(m[1])} m de radio en '),
	(r'^Island at the point ', 'Isla del punto '), (r'^Sea at the point ', 'Mar del punto '),
	(r'^Ecoregion of the point ', 'Ecorregión del punto '), (r'^Biome of the point ', 'Bioma del punto '),
	(r'^Protected area “', 'Espacio protegido “'), (r'\(country, FAO GAUL', '(país, FAO GAUL'),
	(r'\(administrative unit, FAO GAUL', '(unidad administrativa, FAO GAUL'),
	(r'Administrative unit (\S+) of level (\d) \(FAO', r'Unidad administrativa \1 de nivel \2 (FAO'),
	(r'Municipality (\d+) of Spain \(IGN\)', r'Municipio \1 de España (IGN)'),
	(r', municipality of Spain \(IGN\)', ', municipio de España (IGN)'),
	(r'\bIHO sea area, Marine Regions\)', 'área marina de la IHO, Marine Regions)'),
	(r'\bIHO sea areas, Marine Regions\)', 'áreas marinas de la IHO, Marine Regions)'),
	(r'\bSea (\d+) \(', r'Mar \1 ('), (r'\bProtected area WDPA (\d+)', r'Espacio protegido WDPA \1'),
	(r'^Study area «(.+)» \((\d+) polygons?, ', r'Zona de estudio «\1» (polígonos: \2, '), (r'^Study area «', 'Zona de estudio «'),
	(r', names in the field ', ', nombres en el campo '),
	(r'\bEcoregion (\d+) of RESOLVE', r'Ecorregión \1 de RESOLVE'), (r'\bBiome (\d+) of RESOLVE', r'Bioma \1 de RESOLVE'),
	(r'^Observed event of Copernicus EMS ', 'Evento observado de Copernicus EMS '),
	(r'\((ecoregion|biome) (\d+) of RESOLVE', lambda m: f"({'ecorregión' if m[1] == 'ecoregion' else 'bioma'} {m[2]} de RESOLVE"),
	(r'^Watershed of level (\d+) of HydroBASINS at the point ', r'Cuenca de nivel \1 de HydroBASINS en el punto '),
	(r'\bWatershed (\d+) of HydroBASINS', r'Cuenca \1 de HydroBASINS'),
	(r', with every basin upstream', ', con todas las cuencas de aguas arriba'),
	(r'^File ', 'Archivo '), (r'^GeoJSON geometry \((\d+) features?\)$', r'Geometría GeoJSON (entidades: \1)'))]


def region_text_es(text):
	"""TEXT, the region of report.region_text (without its within), in Spanish."""
	for pattern, spanish in REGION_ES:
		text = pattern.sub(spanish, text)
	return text


def region(value, names=None):
	"""report.region_text of the region VALUE in Spanish, also its within."""
	if not isinstance(value, dict):
		return str(value)
	text = region_text_es(report.region_text({k: v for k, v in value.items() if k != 'within'}, names))
	return text + (f" dentro de {region(value['within'], names)}" if isinstance(value.get('within'), dict) else '')


def text(english):
	"""A fixed text of the report in Spanish (TEXTS), or as it is without a translation."""
	m = re.fullmatch(r'the latest (\d+) of (\d+) steps: all of them in the CSV', english)  # rows_note of the MCP server
	return f'los últimos {m[1]} de {m[2]} pasos: todos, en el CSV' if m else TEXTS.get(english, english)


def heading(english):
	"""The heading in Spanish of a section of the manual, by that in ENGLISH (monitoreo.wiki.HEADINGS)."""
	return next((es for es, en in wiki.HEADINGS.values() if en == english), english)


def long_date(d):
	return f'{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}'


def title(item, english):
	"""The title in Spanish of a result: that of the page (title_es), else that of its call; ENGLISH, its title in
	English, without any."""
	if item.get('title_es'):
		return item['title_es']
	spanish = None if item.get('title') else report.item_title_es(item['tool'], item.get('args') or {})
	return english if not spanish or spanish.startswith(item['tool']) else spanish


def stretch(st):
	"""How the colours of a map were stretched (its stretch, see maps.stretch_of) in Spanish."""
	return TEXTS.get(st.get('text')) or publish.stretch_text_es(st) or st.get('text') or ''


def label(text):
	"""The name of a fact or the header of a column in Spanish, with its unit: «Value (days)», «Valor (días)»."""
	if text in LABELS:
		return LABELS[text]
	m = re.fullmatch(r'(.+?) \((.*)\)', text)
	if m and m[1] in LABELS:
		return f'{LABELS[m[1]]} ({unit(m[2])})'
	return re.sub(r'^Percentile ', 'Percentil ', text)


def unit(text):
	"""A unit of publish.unit_text in Spanish."""
	text = re.sub(r'^per year$', 'por año', text)
	for en, es in UNIT_WORDS_ES:
		text = re.sub(rf'\b{en}\b', es, text)
	return text


number = report.number_es


def cell(text):
	"""A value of a table in Spanish: its number, or a word of MonitorEO (CELLS); the names of places and dates, as they
	are."""
	text = str(text)
	if text in CELLS:
		return CELLS[text]
	if text[:3].isdigit() and text[3:4] == ' ':  # a class of CORINE
		found = landcover.classes_es().get(text)
		if found:
			return found
	if re.fullmatch(r'[-−+]?(\d{1,3}(,\d{3})*|\d+(?=\.))(\.\d+)?(e[-+]?\d+)?', text):
		return number(text)
	words = text.split(', ')
	if all(w in report.FILTERS for w in words):  # the pixel filters of each file
		return ', '.join(CELLS[w] for w in words)
	n = r'([-−]?[\d.,]+)'  # a class between breaks (classes.legend), with its unit
	for pattern, spanish in ((rf'below {n}(.*)', 'menos de {0}{u}'), (rf'{n}(.*) or more', '{0}{u} o más'),
	                         (rf'{n} to {n}(.*)', '{0} a {1}{u}')):
		m = re.fullmatch(pattern, text)
		if m:
			return spanish.format(*map(number, m.groups()[:-1]), u=unit(m.groups()[-1]))
	m = re.fullmatch(r'days (\d+-\d+)', text)  # a part of the year of 16 days (trends.part_label)
	return f'días {m[1]}' if m else dates(text)


def method(text):
	"""A method of report.METHODS in Spanish, with what changed in the NBR of Sentinel-2 (catalog.NBR_S2_CHANGE), if any."""
	for key, english in report.METHODS.items():
		if text == english or text.startswith(english + ' The NBR of Sentinel-2 is that of'):
			if text == english:
				return METHODS[key]
			relative = key == 'burn_severity_rdnbr'
			return METHODS[key] + ' ' + NBR_CHANGE.format(index='RdNBR' if relative else 'dNBR',
			                                              classes='de Miller y Thode 2007' if relative else 'del USGS')
	return None


def _class_names(text):
	"""TEXT of a condition with the names of the classes of the land cover maps, which go with their code, replaced by marks
	that the rules of _WHERE do not change: (text, names); the names in Spanish for those of CORINE (landcover.NAMES_ES),
	and as in the map for the others (80 Permanent water bodies)."""
	from . import landcover
	found = sorted({f'{c} {n}' for m in landcover.maps() for c, n in m['names'].items()}, key=len, reverse=True)
	kept, spanish = [], landcover.classes_es()

	def mark(m):
		kept.append(spanish.get(m[0], m[0]))
		return f'\x00{len(kept) - 1}\x00'
	return re.sub('|'.join(rf'(?<![\w.]){re.escape(n)}(?!\w)' for n in found), mark, text), kept


def fact(name, text, args=None, result=None, names=None):
	"""The fact (NAME, TEXT) of report.item_facts, of the call ARGS and its RESULT, in Spanish: (name, text)."""
	args, text, out = args or {}, str(text), None
	if name == 'Region' and args.get('region'):
		out = region(args['region'], names)
	elif name == 'Study area' and args.get('area'):
		out = region(args['area'], names)
	elif name == 'Variable':
		entry = report.publish_entry(args.get('variable') or report.fire_variable(args), args.get('sensor'))
		out = f"{entry['vname']} ({entry['index']})" if entry and entry.get('vname') and text.endswith(f"({entry['index']})") else text
	elif name == 'Other variable (right axis)':
		entry = report.publish_entry(args.get('other_variable'), args.get('other_sensor') or args.get('sensor'))
		if entry and entry.get('vname') and entry.get('name'):
			text = text.replace(entry['name'], entry['vname'], 1)
	elif name == 'Warnings':
		out = report.warnings_line((result or {}).get('warnings') or [text], warnings_es.spanish)
	elif name == 'Areas' and args.get('pairs'):  # the names of the areas, as given
		pairs = [p if isinstance(p, (list, tuple)) else (p.get('affected'), p.get('control')) for p in args['pairs']]
		out = f'{len(pairs)} pares, afectada y control (y su diferencia): ' + '; '.join(f'{a} y {c}' for a, c in pairs)
	elif name == 'Offset of the dNBR' and args.get('offset_region'):
		out = (f"{number(text.partition(', the median dNBR')[0])}, el dNBR mediano de la región de corrección "
		       f"({region(args['offset_region'], names)}), restado del dNBR antes de sus clases e índices (Miller y Thode 2007; "
		       'Parks et al. 2014)')
	elif name == 'Colours':
		out = colours(text, result or {})
	elif name == 'Pixels without data':
		out = no_data((result or {}).get('no_data')) or text
	elif name == 'Method':
		out = method(text)
	elif name in ('Expected by chance', 'Expected to be false') and isinstance((result or {}).get('by_chance'), dict):
		out = chance_text(result['by_chance'])
	if out is None:
		kind = re.sub(r' \(.*\)$', '', name) if name.startswith('Changed') else name
		out, kept = _class_names(text) if RULES.get(kind) is _WHERE or kind == 'Classes of the land cover map' else (text, [])
		for pattern, spanish in RULES.get(kind, ()):
			out = re.sub(pattern, spanish, out)
		for i, words in enumerate(kept):
			out = out.replace(f'\x00{i}\x00', words)
		out = dates(out)
		if kind in NAMED:  # their numbers, not those of the names of their regions
			out = re.sub(rf'(?<![\w.,]){N}(?= ha\b| manchas\b| %\))|(?<=\(){N}(?= %\))|(?<=≥ ){N}', lambda m: number(m[0]), out)
			out = re.sub(rf'(?<![\w.,]){N} \({N} a {N}\)', lambda m: re.sub(N, lambda n: number(n[0]), m[0]), out)
		elif name not in NUMBERS:
			out = re.sub(r'(?<![\w.,-])\d{1,3}(?:,\d{3})+(?![\w,])', lambda m: number(m[0]), out)
			out = warnings_es._comma(out)
	threshold = name.startswith('Changed area')
	changed = re.fullmatch(r'Changed(?: area)? \((.+)\)', name)
	between = re.fullmatch(r'Changed between consecutive maps(?: \((.+)\))?', name)
	if between:
		return 'Superficie que cambió entre mapas seguidos' + (f' ({between[1]})' if between[1] else ''), out
	return (f'Superficie que cambió ({warnings_es._comma(changed[1]) if threshold else changed[1]})' if changed else label(name)), out


def colours(text, result):
	"""The range of the colours of a map (report.colours_text) in Spanish, with how it was computed (its stretch)."""
	head, _, how = text.partition(': ')
	head = re.sub(r'^red, green and blue reflectance from ', 'reflectividad del rojo, el verde y el azul de ', head)
	head = re.sub(r' over all the frames$', ' en todos los fotogramas', head)
	head = re.sub(r'(\S+) to (\S+)(.*)$', lambda m: f'{number(m[1])} a {number(m[2])}{unit(m[3])}', head, count=1)
	st = result.get('stretch') if isinstance(result.get('stretch'), dict) else None
	how = stretch(st) or how if st else 'el mismo en todos los fotogramas' if how == 'the same in every frame' else how
	return f'{head}: {how}' if how else head


def no_data(said):
	"""coverage.no_data_text of SAID (coverage.no_data) in Spanish, or None."""
	if not isinstance(said, dict) or not said.get('why'):
		return None
	p = said['percent']
	pct = 'Menos del 0,1 %' if p < 0.1 else 'Más del 99 %' if 99.5 <= p < 100 else \
		'El ' + (f'{p:.1f}' if p < 9.95 else f'{p:.0f}').replace('.', ',') + ' %'
	kept = said['of'] == 'kept'
	part = f"{pct} de {'los píxeles que dejan las condiciones' if kept else 'la región'} no tiene"
	if said['why'] == 'value':
		return f'{part} ningún valor en el mapa.'
	part += f" datos en {'uno de los dos periodos, o en ninguno' if said.get('compared') == 'periods' else 'el mapa'}: "
	few = {'z': ', o lo tienen muy pocos años de la referencia', 'trend': ', o lo tienen muy pocos años'}.get(said.get('compared'), '')
	if said['why'] == 'images':
		return f'{part}ninguna imagen tiene ahí un valor{few}.'
	return (f"{part}{warnings_es._filters(', '.join(said['filters']))} esos píxeles de todas las imágenes, o {'de demasiadas para una suma completa, o ' if said.get('sum') else ''}ninguna imagen tiene ahí "
	        f"un valor{few}. Compáralo con el mapa sin {'los filtros' if len(said['filters']) > 1 else 'el filtro'}.")


def legend(text):
	"""The text of the legend of a map without a ramp (report.map_style) in Spanish."""
	m = re.fullmatch(r'True colour \(red, green, blue\): reflectance from (\S+) to (\S+)', text)
	return f'Color verdadero (rojo, verde, azul): reflectividad de {number(m[1])} a {number(m[2])}' if m else \
		{'No significant pixel': 'Ningún píxel significativo', 'No valid pixel': 'Ningún píxel válido'}.get(text, text)


def class_label(text):
	"""The label of a class of the burn severity in a legend (fire.class_label) in Spanish; another one, as it is."""
	name, bracket, values = text.partition(' (')
	if name not in SEVERITY_CLASSES_ES:
		return cell(text)  # also a class between breaks (below 0)
	return SEVERITY_CLASSES_ES[name] + (bracket + warnings_es._comma(values.replace(' to ', ' a ')) if bracket else '')


def area_rows(result):
	"""Every row of the area by class RESULT: those of its CSV, if the answer of the MCP server has only the first ones (note)."""
	rows = result.get('rows') or []
	if not (result.get('note') and result.get('csv') and os.path.isfile(result['csv'])):
		return rows
	names = ('class', 'ha', 'percent', 'coverage', 'by_chance_ha', 'no_data_ha', 'n_images', 'partial', 'low_coverage')
	return [{**r, **{k: None if r[k] in (None, '') else float(r[k]) for k in names if k in r and k != 'class' or k == 'class' and
	                 re.fullmatch(r'-?[\d.]+', r.get(k) or '')}} for r in publish._read_csv(result['csv'])]


def trends_chart(result, args, title):
	"""The chart of the trends of RESULT (the answer of trend_table to the call ARGS, with the values of each year: yearly) in
	Spanish, a PNG (bytes) as that of services.trend_table, with TITLE; None without matplotlib, trends or those values."""
	from . import charts
	trends, yearly = result.get('trends') or [], result.get('yearly') or []
	if not yearly or not any(t.get('slope') is not None for t in trends):
		return None

	# the zones of each region, as its table: «Doñana: trees», «Doñana: árboles»
	zones = {t['region']: f"{t['feature']}: {cell(t['zone_label'])}" for t in trends if t.get('zone_label') is not None}
	source = result.get('data_source')
	try:
		with charts.language('es'):
			return charts.trends_png(
				[{**r, 'region': zones.get(r['region'], r['region'])} for r in yearly],
				[{**t, 'region': zones.get(t['region'], t['region']), 'label': cell(t['label'])} for t in trends], None, title,
				publish._ylabel_text(result.get('ylabel'), args, 'es') or None,
				source=source and fact('Data source', source, args, result)[1], season=result.get('season'))
	except ImportError:  # no matplotlib
		return None


def areas_chart(result, args, title):
	"""The chart of the area by class RESULT (the answer of area_by_class to the call ARGS) in Spanish, a PNG (bytes) as that of
	services.area_by_class, with TITLE; None without matplotlib or rows. Its rows are those of its CSV, if the answer has only
	the first ones. The classes of CORINE have their name in Spanish; those of the other maps, that of the map."""
	from . import charts, classes
	from .classes import LANDCOVER_COLOURS
	rows, mode = area_rows(result), result.get('mode')
	if not rows:
		return None
	if mode == 'transitions':  # the broad land covers
		found = [{'label': c['en'], 'colour': LANDCOVER_COLOURS.get(c['key'])} for c in landcover.classes()]
	else:  # the answer of the MCP server has no colours
		found = result.get('classes') or (publish._area_classes(args, result['csv']) if result.get('csv') and os.path.isfile(
			result['csv']) else [])
	colours = {cell(c['label']): c['colour'] for c in found if c.get('colour')}
	source = result.get('data_source')
	source = source and fact('Data source', source, args, result)[1]
	try:
		with charts.language('es'):
			if mode == 'transitions':  # of the first region, as in English
				first = [r for r in result.get('by_landcover') or [] if r['region'] == rows[0]['region']]
				return charts.sankey_png([(cell(r['from_label']), cell(r['to_label']), r['ha']) for r in first], colours, None,
				                         title + (f" ({rows[0]['region']})" if len({r['region'] for r in rows}) > 1 else ''),
				                         (str(args.get('year') or ''), str(args.get('other_year') or '')), source=source,
				                         note=classes.chart_note(result.get('by_pair'), rows[0]['region'], es=True))
			rows = [{**r, 'label': cell(r['label'])} for r in rows]
			if result.get('step'):
				return charts.area_steps_png(rows, colours, None, title, source=source, step=result['step'], season=result.get('season'))
			return charts.areas_png(rows, colours, None, title, source=source)
	except ImportError:  # no matplotlib
		return None


def episodes(text):
	"""The caption of the table of the episodes (report.episodes_table) in Spanish."""
	at = r'(?:\|z\| ≥ (\S+)|the threshold)'
	m = re.fullmatch(rf'Episodes \(consecutive steps with {at} of the same sign\), the latest first', text)
	none = m or re.fullmatch(rf'No episode: no step with {at}', text)
	if not none:
		return text
	limit = f'|z| ≥ {number(none[1])}' if none[1] else 'el umbral'
	return f'Episodios (pasos consecutivos con {limit} del mismo signo), los más recientes primero' if m else \
		f'Ningún episodio: ningún paso con {limit}'


def table(found):
	"""A table of report.item_table, (columns, rows), in Spanish; None without it."""
	names = {'Region', 'File'}  # their values are names, as given: a region «18087» or «May», but those of a control ring
	return found and ([label(x) for x in found[0]], [
		[v if v is None else RING_NAMES.get(v, v) if name in names else cell(v) for name, v in zip(found[0], row)]
		for row in found[1]])


def words(found):
	"""The values of a table of report.item_table (columns, rows) that are written otherwise in Spanish, {column: {English:
	Spanish}}, for the page of the assistant: the words of MonitorEO, the classes between breaks (below 0: menos de 0), the
	numbers (9,160: 9160) and the dates, as the report writes them (see table); not the names."""
	out = {}
	for name, *values in zip(found[0], *found[1]):
		spanish = (lambda v: RING_NAMES.get(v, v)) if name in ('Region', 'File') else cell
		known = {v: spanish(v) for v in values if isinstance(v, str) and spanish(v) != v}
		if known:
			out[name] = known
	return out


def chance_text(info):
	"""classes.chance_text in Spanish: the hectares of the classes of a trend expected by chance (INFO: classes.by_chance)."""
	def num(v, spec=None):
		return number(classes.chance_number(v, spec))
	ar1 = info.get('test') == 'mk-ar1'
	down, up, tested = (num(info[k]) for k in ('decrease_ha', 'increase_ha', 'tested_ha'))
	if info.get('fdr') is not None:
		q, share = num(info['fdr'], 'g'), num(100 * info['fdr'], '.3g')
		both, false = info['decrease_ha'] + info['increase_ha'], info['false_ha']
		if info.get('m') == 0:
			return f'Tasa de falsos descubrimientos q = {q} (Benjamini-Hochberg): ningún píxel con un valor p que comparar.'
		if not both:
			least = info.get('min_q')
			return (f'Ningún píxel es significativo con la tasa de falsos descubrimientos q = {q} (Benjamini-Hochberg)' + (
				f'; la menor q con alguno es {num(least, ".3g")}' if least else '') + '. Eso no prueba que no haya tendencia: con '
				'pocos años solo se ven las fuertes.')
		p = f", p ≤ {num(info['p_star'], '.3g')}" if info.get('p_star') else ''
		less, which = min((info['decrease_ha'], 'descenso'), (info['increase_ha'], 'aumento'))
		return (f'Tasa de falsos descubrimientos q = {q} (Benjamini-Hochberg{p}): en muchas regiones parecidas, de media sería falso como '
		        f'mucho el {share} % de lo significativo; de las {num(both)} ha significativas de aquí, unas {num(false)} ha, entre descensos '
		        'y aumentos. Es una media, no un límite: en una sola región puede ser mucho más' + (
		        ', y es algo más si cada año depende del anterior (mk-ar1 corrige la mayor parte, no todo)' if ar1 else
		        ', y es más si cada año depende del anterior (la prueba mk-ar1 corrige la mayor parte)') + '.' + (
		        f' Las {num(less)} ha de {which} son menos que esas: todas podrían ser falsas.' if 0 < less < false else ''))
	a, share, every, half = num(info['alpha'], 'g'), num(100 * info['share'], '.2g'), num(info['expected_ha']), num(info['expected_ha'] / 2)
	few = f", pues con {info['years']} años la prueba da menos del {num(100 * info['alpha'], 'g')} %" if info['share'] < info['alpha'] else ''
	return (f'Esperado por azar: si ningún píxel tuviera tendencia, unas {every} ha (el {share} % de las {tested} ha analizadas{few}) '
	        f'tendrían igualmente p < {a}, {half} ha de descenso y {half} ha de aumento; aquí son {down} ha y {up} ha. Es una '
	        'media, no un límite: los píxeles vecinos cambian juntos, y en una sola región el azar puede dar mucho más o mucho '
	        'menos' + (', y da algo más si cada año depende del anterior (mk-ar1 corrige la mayor parte, no todo)' if ar1 else
	        ', y da más si cada año depende del anterior (la prueba mk-ar1 corrige la mayor parte)') +
	        '. La tasa de falsos descubrimientos (fdr) limita, de media, la parte falsa de lo significativo.')
