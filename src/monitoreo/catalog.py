"""Catalog of variables of MonitorEO (catalog.json): fields (what each field of a variable is), collections (dates of
the Earth Engine collections), datasets (how to cite each Earth Engine dataset, as its page of the Earth Engine catalog
suggests: references and the credit line of its terms of use), methods (references of the methods: trends, burn
severity, pixel filters, Earth Engine), references (the bibliography: citation and DOI or URL of each reference, by
its ID), variables (each with the references of its formula or algorithm), landcover (the land cover maps of the land
cover masks) and classes (the tables of classes of the categorical layers, ECOREGION and BIOME: the code, name and
colour of each class; see monitoreo.categorical). monitoreo.references gathers the references of each result."""

import difflib
import json
import os
import re
import unicodedata

CATALOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'catalog.json')

# Corrections of entries of catalog.json, applied when an entry is read: ref: {field: value}
FIXES = {
	32: {'scale': 0.1},  # Lai of MCD15A3H has a scale of 0.1 (raw 58 = 5.8 m2/m2 in the Amazon rain forest), not 0.01
}

# Variables added to those of catalog.json: {ref: (entry of catalog.json it copies, changes)}. Their refs start at
# 101, so that they never collide with the entries of catalog.json.
NBR_PALETTE = ['7a0403', 'c0392b', 'e67e22', 'f5cba7', 'f2efe6', 'b8e186', '7fbc41', '4d9221', '276419']
EXTRA = {
	101: (3, {'index': 'NBR', 'ft': 'N(nir,swir2)', 'f': '(SR_B5 - SR_B7) / (SR_B5 + SR_B7)'}),  # Landsat
	# the NBR of Sentinel-2 (its dNBR), as its RBR and RdNBR (103, 144): B8A (865 nm, 20 m, narrow as the NIR of Landsat
	# OLI, band 5, and with the pixel of B12) and B12. Until v0.3.127 the NBR and the RdNBR used B8 (842 nm, 10 m,
	# broad): their values changed (NBR_S2_NOTE)
	102: (4, {'index': 'NBR', 'ft': 'N(B8A,B12)', 'f': '(B8A - B12) / (B8A + B12)'}),  # Sentinel-2
	# RBR: compares a period before and one after a fire (only burn_severity with index 'RBR'); the formula is the NBR
	# of each image: B8A and B12 in Sentinel-2 (NBR5n of Silva-Cardoza et al. 2022), NIR and SWIR2 in Landsat
	103: (4, {'index': 'RBR', 'ft': 'N(B8A,B12)', 'f': '(B8A - B12) / (B8A + B12)', 'm': 20}),  # Sentinel-2
	104: (3, {'index': 'RBR', 'ft': 'N(nir,swir2)', 'f': '(SR_B5 - SR_B7) / (SR_B5 + SR_B7)'}),  # Landsat
	# SCF: snow cover frequency, from the bands of the NDSI of Landsat (entry 5); each image is 100 (snow) or 0 (no
	# snow) with the rules of sensors.SCF, and the mean of the images of a pixel is its frequency
	105: (5, {'index': 'SCF', 'ft': 'SCF(green,nir,swir1)',
	          'f': 'NDSI = (SR_B3 - SR_B6) / (SR_B3 + SR_B6); snow: NDSI >= 0.35, SR_B3 > 0.1 and SR_B5 > 0.1 (Landsat 8 and '
	               '9; in the shadow of the relief, the NDSI >= 0.35 and the green >= 0.08 of the TOA reflectance)'}),
	# Elevation and slope of the Copernicus DEM GLO-30: fixed layers, without dates (maps and their statistics, no
	# time series, trends or comparisons: see variable.is_static); they copy no entry of catalog.json (None)
	106: (None, {'index': 'ELEVATION', 'ft': 'DEM', 'f': 'DEM', 'vname': 'Elevación', 'vname_en': 'Elevation',
	             'vname_fr': 'Elevation', 'vname_de': 'Elevation', 'unit': '[m]', 'minp': 0, 'maxp': 3500,
	             'pm': ['1a9850', '91cf60', 'd9ef8b', 'fee08b', 'fdae61', 'b2734a', '8c510a', 'bdbdbd', 'ffffff']}),
	107: (None, {'index': 'SLOPE', 'ft': 'slope(DEM)', 'f': 'ee.Terrain.slope(DEM)', 'terrain': 'slope',
	             # ee.Terrain.slope: the gradient of the 4 neighbours of each pixel (Zevenbergen & Thorne 1987)
	             'references': ['rizzoli2017', 'zevenbergen1987'],
	             'vname': 'Pendiente', 'vname_en': 'Slope', 'vname_fr': 'Slope', 'vname_de': 'Slope', 'unit': '[°]',
	             'minp': 0, 'maxp': 45,
	             'pm': ['ffffcc', 'ffeda0', 'fed976', 'feb24c', 'fd8d3c', 'fc4e2a', 'e31a1c', 'bd0026', '800026']}),
}
RBR_OFFSET = 1.001  # RBR = dNBR / (NBR before + RBR_OFFSET) (Parks et al. 2014)
# Why the NBR of Sentinel-2 is that of B8A and B12, and that its values changed (the notes of 102 and 144, the texts of
# the results)
NBR_S2_WHY = ('the NBR was defined with the broad band 4 of Landsat TM (García & Caselles 1991; Key & Benson 2006) and '
              'both NIR of Sentinel-2 approximate it, but B8A is narrow as the NIR of Landsat OLI (band 5, that of the '
              'NBR of Landsat 8 and 9 of MonitorEO) and has the 20 m pixel of B12, and the RBR, which divides the dNBR, '
              'needs the same NBR')
NBR_S2_NOTE = ('The NBR of Sentinel-2 (and so its dNBR, RBR and RdNBR) is that of B8A (865 nm, 20 m) and B12 (2190 nm, '
               f'20 m): {NBR_S2_WHY}. Until MonitorEO v0.3.127 the NBR, the dNBR and the RdNBR of Sentinel-2 used the '
               'broad B8 (842 nm, 10 m): their values changed and are not comparable with those of earlier versions. '
               'The thresholds of the classes of the USGS and of Miller & Thode 2007 do not change.')
# the note of the RBR of Sentinel-2 (103), which always used B8A
RBR_S2_NOTE = ('The NBR of Sentinel-2 of the RBR is that of B8A (865 nm, 20 m) and B12 (2190 nm, 20 m), as always; since '
               f'MonitorEO v0.3.128 also that of the dNBR and the RdNBR (until then B8): {NBR_S2_WHY}.')
# the same, for the texts of one index (fire.py, report.py): 'dNBR' or 'RdNBR' and the classes that do not change
NBR_S2_CHANGE = ('The NBR of Sentinel-2 is that of its narrow NIR, B8A (865 nm, 20 m, as the NIR of Landsat OLI), and '
                 'B12: until MonitorEO v0.3.127 it used the broad B8 (842 nm, 10 m), so the {index} of Sentinel-2 of '
                 'earlier versions is not comparable with this one (' + NBR_S2_WHY + '); the thresholds of the classes '
                 'of {classes} do not change.')
RBR = {
	'vname': 'Índice Relativizado de Quema', 'vname_en': 'Relativized Burn Ratio', 'vname_fr': 'Relativized Burn Ratio',
	'vname_de': 'Relativized Burn Ratio', 'two_periods': True, 'minp': -0.5, 'maxp': 1,
	'references': ['parks2014', 'silvacardoza2022'],
	'notes': {'f': 'RBR = dNBR / (NBR before + 1.001), dNBR = NBR before - NBR after the fire, without phenological '
	               'correction and without the factor 1000 of the articles (0.478 here is 478 there), like the dNBR of '
	               'MonitorEO; NBR of B8A and B12 in Sentinel-2 (Silva-Cardoza et al. 2022, '
	               'https://doi.org/10.3390/rs14133122; Parks et al. 2014, https://doi.org/10.3390/rs6031827). It '
	               'compares two periods: burn_severity with index RBR computes it (a continuous map, no classes).'},
}
# RdNBR (Miller & Thode 2007): dNBR / sqrt(|NBR before|), with |NBR before| at least RDNBR_MIN_NBR, the qualifier of
# Howe et al. 2022 (the smallest |NBR| but 0 of the integer NBR x 1000 of the article), so that an NBR before of 0
# does not divide by 0
RDNBR_MIN_NBR = 0.001
RDNBR = {
	'vname': 'dNBR relativo', 'vname_en': 'Relative differenced Normalized Burn Ratio',
	'vname_fr': 'Relative differenced Normalized Burn Ratio', 'vname_de': 'Relative differenced Normalized Burn Ratio',
	'two_periods': True, 'minp': -0.5, 'maxp': 1.2,
	'references': ['miller2007', 'howe2022'],
	'notes': {'f': 'RdNBR = dNBR / sqrt(|NBR before|), with |NBR before| at least 0.001 (Howe et al. 2022), dNBR = NBR '
	               'before - NBR after the fire (Miller & Thode 2007, https://doi.org/10.1016/j.rse.2006.12.006), '
	               'without the offset of the dNBR of the unburned area around the fire and without the factor 1000 of '
	               'the article (0.641 here is 641 there), like the dNBR of MonitorEO. Severity classes of the article '
	               '(its Table 4, from the composite burn index of 14 fires of the Sierra Nevada of California): '
	               'unchanged < 0.069, low 0.069 to 0.316, moderate 0.316 to 0.641, high >= 0.641. NBR of B8A and B12 in '
	               'Sentinel-2, as its dNBR and RBR (Howe et al. 2022, https://doi.org/10.3390/rs14205249, who compared '
	               'the RdNBR of Sentinel-2 and Landsat 8, used B8), NIR and SWIR2 in Landsat (bands 4 '
	               'and 7 of the Landsat TM of the article), bands 2 and 7 of the daily surface reflectance in MODIS '
	               '(Veraverbeke et al. 2010, https://doi.org/10.1016/j.rse.2010.05.029). It compares two periods: '
	               'burn_severity with index RdNBR computes it (a continuous map and its classes).'},
}
# The RdNBR of MODIS (see EXTRA): bands 2 (NIR, 841-876 nm) and 7 (SWIR, 2105-2155 nm) of the daily surface
# reflectance of Terra (MOD09GA) and Aqua (MYD09GA), 500 m, with the pixel filters of their band state_1km
# (sensors.PRODUCTS)
RDNBR_MODIS = {
	'sensor': 'Modis', 'm': 500, 'tr': 'daily', 'unit': '[unitless]', 'scale': 0.0001, 'offset': 0,
	'ft': 'N(sur_refl_b02,sur_refl_b07)', 'f': '(sur_refl_b02 - sur_refl_b07) / (sur_refl_b02 + sur_refl_b07)',
	'clouds_bandQA': 'state_1km', 'water_bandQA': 'state_1km', 'snow_bandQA': 'state_1km',
	'aerosols_bandQA': 'state_1km', 'large_areas': True,
	'references': ['miller2007', 'howe2022', 'veraverbeke2010'],
	'notes': dict(RDNBR['notes'], m='500 m: the classes of Miller & Thode 2007 come from Landsat (30 m); a pixel of '
	                                '500 m mixes burned and unburned land, so its RdNBR is less extreme, the hectares '
	                                'of each class are approximate and small fires are missed'),
}
NBR = {
	'type': 'Perturbaciones', 'type_en': 'Disturbances', 'type_fr': 'Disturbances', 'type_de': 'Disturbances',
	'vname': 'Índice Normalizado de Quema', 'vname_en': 'Normalized Burn Ratio',
	'vname_fr': 'Normalized Burn Ratio', 'vname_de': 'Normalized Burn Ratio', 'minp': -0.5, 'maxp': 1,
	'pm': NBR_PALETTE, 'pg': '#7a0403', 'references': ['garcia1991'],  # the NBR (Key & Benson 2006: burn severity)
	'notes': {'f': 'Burn severity: dNBR = NBR before - NBR after the fire (compare_series or download_comparison give '
	               'after - before, that is -dNBR); dNBR > 0.1 burned (Key & Benson 2006).'},
}
SCF_PALETTE = ['f7fbff', 'deebf7', 'c6dbef', '9ecae1', '6baed6', '4292c6', '2171b5', '08519c', '08306b']
SCF = {
	'vname': 'Frecuencia de nieve', 'vname_en': 'Snow cover frequency', 'vname_fr': 'Snow cover frequency',
	'vname_de': 'Snow cover frequency', 'unit': '[%]', 'minp': 0, 'maxp': 100, 'pm': SCF_PALETTE, 'pg': '#4292c6',
	'metric': 'mean',  # the only metric: the mean of the images (100 or 0) of a pixel is its frequency
	'axis': 'Snow Cover Frequency (SCF)',  # title of the y axis of the charts, before the unit
	'notes': {
		'ft': 'Snow cover frequency (SCF): % of the clear observations of each pixel with snow or ice. In the sun, snow '
		      'is NDSI >= 0.35, green > 0.1 and NIR > 0.1 (surface reflectance), without the pixels flagged as water. In '
		      'the shadow of the relief (hillShadow of the SRTM with the sun of each scene), above 1500 m, snow is NDSI '
		      '>= 0.35 and green >= 0.08 of the TOA reflectance; below 1500 m, no data. Clouds: QA_PIXEL bits 3 and 9 '
		      '(cloud shadows are kept); scenes with less than 80 % of clouds. The thresholds were set in Sierra Nevada. '
		      'Its only metric is the mean.',
		'metric': 'it is the mean of the images of each pixel (100 = snow, 0 = no snow), that is, the % of the clear '
		          'observations with snow',
		'filters': 'fixed: clouds and water are always removed and snow and aerosols never, whatever the quality',
	},
}
# The SCF of MODIS (Terra MOD10A1, Aqua MYD10A1): from the daily snow product, with the NDSI threshold of the SCF of
# Landsat (NDSI_Snow_Cover is 100 x the NDSI, 0-100; 200-255 are flags: see sensors.PRODUCTS)
SCF_MODIS_NOTES = {
	'ft': 'Snow cover frequency (SCF) of MODIS: % of the clear observations of each pixel with snow or ice, from the '
	      'daily snow product of Terra (MOD10A1) or Aqua (MYD10A1), 500 m. Each image is 100 where NDSI_Snow_Cover >= 35 '
	      '(an NDSI of 0.35, the threshold of the SCF of Landsat) and 0 where it is 0 to 34; clouds (250), inland water '
	      'and ocean (237, 239), night and the other flags (200-255) have no data. It needs no rule of the shadow of '
	      'the relief: its NDSI is that of the TOA reflectance, without thresholds of brightness, and the screens of '
	      'the product do not take the snow away in the shadow (checked against the SCF of Landsat 8 and 9 with its rule of the shadow, on the 112 days of both from November to May of 2014-15 to 2024-25 in the high Sierra Nevada, MODIS Terra saw 98.4 % of the snow '
	      'of Landsat both in the shadow and in the sun, on its pixels of 500 m). Its only metric is the mean.',
	'metric': SCF['notes']['metric'],
	'filters': SCF['notes']['filters'],
}
SCF_MODIS_F = 'NDSI_Snow_Cover >= 35 -> 100; 0-34 -> 0; 200-255 (clouds, water, night, fill values) -> no data'
# The SCF of Sentinel-2: the rules of the SCF of Landsat on its bands (sensors.SCF), its clouds from Cloud Score+
SCF_S2_NOTES = {
	'ft': 'Snow cover frequency (SCF) of Sentinel-2: % of the clear observations of each pixel with snow or ice, with the '
	      'rules of the SCF of Landsat. In the sun, snow is NDSI >= 0.35, green (B3) > 0.1 and NIR (B8) > 0.1 (L2A '
	      'surface reflectance; the NDSI with the SWIR1, B11, of 20 m), without the pixels of water of the SCL. In the '
	      'shadow of the relief (hillShadow of the SRTM with the mean sun of each scene), above 1500 m, snow is NDSI >= '
	      '0.35 and green >= 0.08 of the Level-1C TOA reflectance of the same scene; below 1500 m, no data. Clouds: '
	      'Cloud Score+ cs_cdf below 0.6; scenes with less than 80 % of clouds. The thresholds were set in Sierra '
	      'Nevada. Since 2017; an image every 5 days. Its only metric is the mean.',
	'metric': SCF['notes']['metric'],
	'filters': SCF['notes']['filters'],
}
SCF_S2_F = ('NDSI = (B3 - B11) / (B3 + B11); snow: NDSI >= 0.35, B3 > 0.1 and B8 > 0.1 (in the shadow of the relief, '
            'the NDSI >= 0.35 and the green >= 0.08 of the TOA reflectance of the Level-1C scene)')
# Snow cover days (SCD): the days with snow of each pixel, from the images of its SCF (the same rules and pixel
# filters), summed month by month (composite.days): the only metric 'days'
SCD = dict(SCF, **{
	'vname': 'Días de nieve', 'vname_en': 'Snow cover days', 'vname_fr': 'Snow cover days',
	'vname_de': 'Snow cover days', 'unit': '[days]', 'minp': 0, 'maxp': 240,
	'metric': 'days',  # the only metric: the SCF of each month times its days, summed (composite.days)
	'axis': 'Snow Cover Days (SCD)',  # title of the y axis of the charts, before the unit
	'notes': {
		'ft': 'Snow cover days (SCD): the days with snow or ice of each pixel in a window (a year, a season, a month), '
		      'estimated from the images of its snow cover frequency (SCF: each image 100 = snow or 0 = no snow, with '
		      'the rules and the pixel filters of the SCF of its sensor): the sum over the calendar months of the window '
		      'of the SCF of each month (the mean of its clear images) times the days of that month in the window. A '
		      'month without any clear image on a pixel takes the SCF of the other months of the window (their mean, '
		      'weighted by their days), so the days are the SCF of the window weighted by months times its days. With an '
		      'image every few days (Sentinel-2: 5, since 2017; Landsat: 8 to 16; fewer with clouds) it is an estimate, '
		      'better with more images (n_images); MODIS (daily, 500 m) follows the days better. Over several years or '
		      'seasons (a map of a long period) it is the mean of the days of each of them. Its only metric is days.',
		'metric': 'it is the SCF of each month times its days, summed over the months (see the formula): the snow '
		          'cover days have no other metric',
		'filters': SCF['notes']['filters'],
	},
})
EXTRA.update({
	# the SCF of MODIS Terra and Aqua, from their NDSI (entries 6 and 7)
	151: (6, {'index': 'SCF', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F, 'notes': SCF_MODIS_NOTES,
	          'references': ['hall1995', 'riggs2017', 'hammond2018']}),
	152: (7, {'index': 'SCF', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F, 'notes': SCF_MODIS_NOTES,
	          'references': ['hall1995', 'riggs2017', 'hammond2018']}),
	# the snow cover days of Landsat (the images of the SCF of entry 105) and of MODIS Terra and Aqua (151, 152)
	153: (5, {'index': 'SCD', 'ft': 'SCF(green,nir,swir1)', 'f': EXTRA[105][1]['f'] + '; days: the SCF of each month '
	          'x its days, summed', 'references': ['hall1995', 'macander2015']}),
	154: (6, {'index': 'SCD', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F + '; days: the SCF of each month x its '
	          'days, summed', 'references': ['hall1995', 'riggs2017', 'hammond2018', 'gascoin2015']}),
	155: (7, {'index': 'SCD', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F + '; days: the SCF of each month x its '
	          'days, summed', 'references': ['hall1995', 'riggs2017', 'hammond2018', 'gascoin2015']}),
	# the SCF and the snow cover days of Sentinel-2, from the bands of its NDSI (entry 8), at the 20 m of its SWIR1
	156: (8, {'index': 'SCF', 'ft': 'SCF(B3,B8,B11)', 'f': SCF_S2_F, 'm': 20, 'notes': SCF_S2_NOTES,
	          'references': ['hall1995', 'gascoin2019']}),
	157: (8, {'index': 'SCD', 'ft': 'SCF(B3,B8,B11)', 'f': SCF_S2_F + '; days: the SCF of each month x its days, '
	          'summed', 'm': 20, 'references': ['hall1995', 'gascoin2019']}),
})
# Snow melt-out day (SMOD): the day of the year when the snow of each pixel goes, from the images of its SCF (the same
# rules and pixel filters, and in Landsat and Sentinel-2 its rule of the shadow of the relief): the first clear image without snow after the last one with snow, in
# each season of each year (composite.melt): the only metric 'melt'. Earlier is blue-green, later dark blue.
SMOD_PALETTE = ['ffffd9', 'edf8b1', 'c7e9b4', '7fcdbb', '41b6c4', '1d91c0', '225ea8', '253494', '081d58']
SMOD_F = '; melt-out: the day of the year of the first clear image without snow after the last one with snow'
SMOD = dict(SCF, **{
	'vname': 'Día de deshielo', 'vname_en': 'Snow melt-out day', 'vname_fr': 'Snow melt-out day',
	'vname_de': 'Snow melt-out day', 'unit': '[day of year]', 'minp': 1, 'maxp': 243, 'pm': SMOD_PALETTE,
	'pg': '#225ea8',
	'metric': 'melt',  # the only metric: the day of the first image without snow after the last with snow (composite.melt)
	'axis': 'Snow Melt-Out Day (SMOD)',  # title of the y axis of the charts, before the unit
	'notes': {
		'ft': 'Snow melt-out day (SMOD): the day of the year (1 = 1 January) when the snow of each pixel goes, in each '
		      'season of each year (by default 1 January to 31 August: from the melt of the low mountain to before the '
		      'first snowfalls of autumn): the day of the first clear image without snow after the last image with '
		      'snow, from the images of its snow cover frequency (SCF: each image snow or no snow, with the rules and '
		      'the pixel filters of the SCF of its sensor: in Landsat and Sentinel-2, with its correction of the shadows '
		      'of the relief; MODIS sees the snow in the shadow as in the sun and needs none). A pixel '
		      'without snow in the whole season takes the day of its first clear image (the snow had gone before, or '
		      'there was none); one whose snow does not go in the season has no data. It is the day of an image, so it '
		      'can be up to the days between two clear images after the real melt-out (Sentinel-2: 5, since 2017; '
		      'Landsat: 8 to 16; more with clouds; MODIS: daily, 500 m). Over several years (a map of a long period) it '
		      'is the mean of the day of each year; a trend is in days per year (negative: earlier). A season across '
		      'the new year counts the days from the 1 January of its spring (those before are 0 or negative). Its only '
		      'metric is melt.',
		'metric': 'it is the day of the first clear image without snow after the last one with snow, in each season '
		          'of each year (see the formula): the snow melt-out day has no other metric',
		'filters': SCF['notes']['filters'],
	},
})
EXTRA.update({
	# the snow melt-out day of Landsat, MODIS Terra and Aqua and Sentinel-2, from the images of their SCF (entries 105,
	# 151, 152 and 156)
	161: (5, {'index': 'SMOD', 'ft': 'SCF(green,nir,swir1)', 'f': EXTRA[105][1]['f'] + SMOD_F,
	          'references': ['hall1995', 'barroudumont2025']}),
	162: (6, {'index': 'SMOD', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F + SMOD_F,
	          'references': ['hall1995', 'riggs2017', 'dietz2012']}),
	163: (7, {'index': 'SMOD', 'ft': 'SCF(NDSI_Snow_Cover)', 'f': SCF_MODIS_F + SMOD_F,
	          'references': ['hall1995', 'riggs2017', 'dietz2012']}),
	164: (8, {'index': 'SMOD', 'ft': 'SCF(B3,B8,B11)', 'f': SCF_S2_F + SMOD_F, 'm': 20,
	          'references': ['hall1995', 'gascoin2019', 'barroudumont2025']}),
})
DEM = {
	'type': 'Topografía', 'type_en': 'Topography', 'type_fr': 'Topography', 'type_de': 'Topography',
	'sensor': 'Copernicus', 'col': 'COPERNICUS/DEM/GLO30_2024_1', 'band': 'DEM', 'm': 30, 'tr': 'fixed',
	'dr': 'fixed layer, without dates (TanDEM-X, 2011-2015)', 'scale': 1, 'offset': 0, 'pg': '#8c510a',
	'large_areas': True,
	'static': True,  # without dates: maps and their statistics, no time series, trends or comparisons
	'references': ['rizzoli2017'],  # the global TanDEM-X DEM, from which the Copernicus DEM comes
	'notes': {
		'ft': 'Copernicus DEM GLO-30 (release 2024_1), from the radar of TanDEM-X (2011-2015), 30 m: a surface model, '
		      'so it gives the height of the canopy and of the buildings, not that of the ground. The slope is that of '
		      'ee.Terrain.slope, in degrees (0 = flat, 90 = vertical); on pixels more than twice as big as those of '
		      'the data, the mean of the slopes of their 30 m pixels. A fixed layer, without dates: maps, GeoTIFFs and '
		      'statistics of the region, but no time series, trends or comparisons; the period, metrics and pixel '
		      'filters do not apply.',
	},
}
# MERIT Hydro v1.0.1 (Yamazaki et al. 2019): the hydrography of the MERIT DEM at 3 arc-seconds (some 90 m), an image
# (not a collection) with the hydrologically adjusted elevation (band elv, m) and the upstream drainage area (band upa,
# km²) of each pixel, among others. A fixed layer, without dates, like the DEM; its own references and notes, not
# those of the Copernicus DEM (each variable of it gives them)
# The aspect of the same DEM (ASPECT, ref 184): an angle, circular (field circular: where conditions across the north,
# the circular mean on bigger pixels, see variable._fixed), with the flat pixels masked
ASPECT = dict(DEM, notes={
	'ft': 'The aspect of the Copernicus DEM GLO-30 (release 2024_1), 30 m: the direction that each slope faces, in '
	      'degrees clockwise from the north (0 and 360 north, 90 east, 180 south, 270 west), from ee.Terrain.aspect '
	      '(the gradient of the 4 neighbours of each pixel, Zevenbergen & Thorne 1987). Flat pixels (slope 0: lakes, '
	      'the sea, some plains) have no aspect and no data. An angle: in where, min greater than max keeps the '
	      'angles across the north (e.g. min 315 and max 45: the slopes that face north; min 135 and max 225: those '
	      'that face south); on pixels more than twice as big as those of the data, the circular mean of its 30 m '
	      'pixels (the angle of the mean of their sines and cosines). The statistics over a region (mean, '
	      'percentiles) are those of the numbers, not circular: classify the slopes with where (or zones) instead. A '
	      'fixed layer, without dates: maps, GeoTIFFs and statistics of the region, but no time series, trends or '
	      'comparisons; the period, metrics and pixel filters do not apply.',
})
EXTRA[184] = (None, {
	'index': 'ASPECT', 'ft': 'aspect(DEM)', 'f': 'ee.Terrain.aspect(DEM), without the flat pixels (slope 0)',
	'terrain': 'aspect', 'circular': True, 'references': ['rizzoli2017', 'zevenbergen1987'],
	'vname': 'Orientación', 'vname_en': 'Aspect', 'vname_fr': 'Aspect', 'vname_de': 'Aspect', 'unit': '[°]',
	'minp': 0, 'maxp': 360,
	# a circular ramp: north blue, east yellow, south red, west green, and north blue again
	'pm': ['2c7bb6', 'abd9e9', 'ffffbf', 'fdae61', 'd7191c', 'fdae61', 'a6d96a', '1a9641', '2c7bb6'],
})
MERIT_HYDRO = dict(DEM, sensor='MERIT Hydro', col='MERIT/Hydro/v1_0_1', band='elv', m=90, image_asset=True,
                   dr='fixed layer, without dates (MERIT Hydro v1.0.1, from MERIT DEM)', pg='#35978f',
                   references=[], notes={})
# CF: cloud frequency, the % of the observations of each pixel with clouds (Wilson & Jetz 2016 computed it from the
# MODIS cloud flags): each image is 100 (cloud) or 0 (clear), with the cloud flags of its sensor (sensors.cf_collection),
# and the mean of the images of a pixel is its frequency. Its pixel filters are none: clouds are what it measures.
CF_PALETTE = ['f7fbff', 'e3e8ee', 'cfd5dc', 'bbc2ca', 'a7afb8', '939ca6', '7f8994', '6b7682', '576370']
CF = {
	'type': 'Clima', 'type_en': 'Climate', 'type_fr': 'Climate', 'type_de': 'Climate',
	'vname': 'Frecuencia de nubes', 'vname_en': 'Cloud frequency', 'vname_fr': 'Cloud frequency',
	'vname_de': 'Cloud frequency', 'unit': '[%]', 'minp': 0, 'maxp': 100, 'pm': CF_PALETTE, 'pg': '#7f8994',
	'scale': 1, 'offset': 0, 'large_areas': True,
	'metric': 'mean',  # the only metric: the mean of the images (100 or 0) of a pixel is its frequency
	'axis': 'Cloud Frequency (CF)',  # title of the y axis of the charts, before the unit
	'references': ['wilson2016'],
	'notes': {
		'ft': 'Cloud frequency (CF): % of the observations of each pixel with clouds. Each image is 100 where its cloud '
		      'flags say cloud and 0 where they say clear: MODIS, state_1km bits 0-1 cloudy or mixed; Sentinel-2, Cloud '
		      'Score+ cs_cdf below 0.6 (the threshold of the cloud filter of MonitorEO); Landsat, QA_PIXEL bit 3 '
		      '(cloud) or bit 9 (medium or high cloud confidence). Cloud shadows are not clouds. Its only metric is the '
		      'mean, and it has no pixel filters: clouds are what it measures. MODIS (daily, 1 km) gives the frequency '
		      'of the climate; Sentinel-2 and Landsat, with an image every 5 to 16 days, only at the time they pass.',
		'metric': 'it is the mean of the images of each pixel (100 = cloud, 0 = clear), that is, the % of the '
		          'observations with clouds',
		'filters': 'none: clouds are what it measures, so no pixel filter applies',
	},
}
# Climate: monthly series of ERA5-Land (reanalysis, 11 km) and TerraClimate (4.6 km), daily precipitation of CHIRPS v3
# (5.5 km) and the bioclimatic variables of WorldClim 1.4 (1960-1990, 1 km, fixed layers). They have no pixel filters
# (no QA bands); the totals of a period (e.g. the annual precipitation) are the metric 'sum' of their images.
CLIMATE_TYPE = {'type': 'Clima', 'type_en': 'Climate', 'type_fr': 'Climate', 'type_de': 'Climate', 'large_areas': True}
PRECIP_PALETTE = ['ffffff', 'deebf7', 'c6dbef', '9ecae1', '6baed6', '4292c6', '2171b5', '08519c', '08306b']
TEMP_PALETTE = ['313695', '4575b4', '74add1', 'abd9e9', 'ffffbf', 'fee090', 'fdae61', 'f46d43', 'd73027', 'a50026']
WATER_PALETTE = ['ffffe5', 'fff7bc', 'fee391', 'fec44f', 'fe9929', 'ec7014', 'cc4c02', '993404', '662506']
SOIL_PALETTE = ['8c510a', 'bf812d', 'dfc27d', 'f6e8c3', 'c7eae5', '80cdc1', '35978f', '01665e', '003c30']
ERA5L = dict(CLIMATE_TYPE, sensor='ERA5-Land', col='ECMWF/ERA5_LAND/MONTHLY_AGGR', m=11132, tr='monthly',
             dr='1950/02/01-now (a few months behind)', scale=1, offset=0, pg='#2171b5',
             references=['munozsabater2021'],
             notes={'ft': 'ERA5-Land (ECMWF, Copernicus Climate Change Service): a reanalysis of the land at 0.1° (some '
                          '11 km), monthly, from 1950 to a few months ago: a model fed with observations, for the '
                          'climate of a region, not of a plot. Precipitation in mm of each month (the sum of a year is '
                          'its total); temperatures of the air at 2 m in °C (the mean, minimum and maximum of each '
                          'month). No pixel filters.'})
TERRACLIMATE = dict(CLIMATE_TYPE, sensor='TerraClimate', col='IDAHO_EPSCOR/TERRACLIMATE', m=4638, tr='monthly',
                    dr='1958/01/01-2024/12/31', scale=1, offset=0, pg='#2171b5', references=['abatzoglou2018'],
                    notes={'ft': 'TerraClimate: monthly climate and water balance at 1/24° (some 4.6 km), 1958-2024, '
                                 'from WorldClim, CRU and JRA55. Precipitation, reference (PET) and actual (AET) '
                                 'evapotranspiration and climatic water deficit (CWD = PET - AET) in mm of each month, '
                                 'soil moisture in mm at the end of the month, vapour pressure deficit in kPa, minimum '
                                 'and maximum temperatures in °C. No pixel filters.'})
CHIRPS = dict(CLIMATE_TYPE, sensor='CHIRPS', col='UCSB-CHC/CHIRPS/V3/DAILY_SAT', m=5566, tr='daily',
              dr='1981/01/01-now (60°S-60°N)', scale=1, offset=0, pg='#2171b5', references=['funk2015'],
              notes={'ft': 'CHIRPS v3 (Climate Hazards Center): daily precipitation in mm at 0.05° (some 5.5 km) from '
                           'satellite infrared and rain gauges, 1981 to now, only between 60°S and 60°N. The sum of a '
                           'month or a year is its total. No pixel filters.'})
WORLDCLIM = dict(CLIMATE_TYPE, sensor='WorldClim', col='WORLDCLIM/V1/BIO', m=928, tr='fixed',
                 dr='fixed layer, without dates (climate of 1960-1990)', offset=0, pg='#d73027',
                 static=True, image_asset=True, references=['hijmans2005'],  # an image, not a collection
                 notes={'ft': 'WorldClim 1.4 (Hijmans et al. 2005): the 19 bioclimatic variables of the climate of '
                              '1960-1990, interpolated from weather stations at 30 arc-seconds (some 1 km). Fixed '
                              'layers, without dates: maps, GeoTIFFs and statistics of the region, but no time series, '
                              'trends or comparisons. Licence CC BY-SA 4.0.'})


def _climate(index, ft, names, unit, lo, hi, palette, **more):
	"""The fields of a climate variable (see EXTRA): its index, formula, names (Spanish, English) and colour ramp."""
	es, en = names
	return dict({'index': index, 'ft': ft, 'f': ft, 'vname': es, 'vname_en': en, 'vname_fr': en, 'vname_de': en,
	             'unit': unit, 'minp': lo, 'maxp': hi, 'pm': palette}, **more)


PRECIP = ('Precipitación', 'Precipitation')
EXTRA.update({
	# cloud frequency of MODIS Terra and Aqua (daily, 1 km), Sentinel-2 (10 m) and Landsat (30 m)
	108: (None, dict(index='CF', ft='CF(state_1km)', template='CF', sensor='Modis', col='MODIS/061/MOD09GA', m=1000,
	                 tr='daily', dr='2000/02/24-now', f='state_1km bits 0-1: 1 (cloudy) or 2 (mixed) -> 100; 0 (clear) '
	                 'or 3 (assumed clear) -> 0')),
	109: (None, dict(index='CF', ft='CF(state_1km)', template='CF', sensor='Modis', col='MODIS/061/MYD09GA', m=1000,
	                 tr='daily', dr='2002/07/04-now', f='state_1km bits 0-1: 1 (cloudy) or 2 (mixed) -> 100; 0 (clear) '
	                 'or 3 (assumed clear) -> 0')),
	110: (None, dict(index='CF', ft='CF(cs_cdf)', template='CF', sensor='Sentinel-2', col='COPERNICUS/S2_SR_HARMONIZED',
	                 m=10, tr='5-days', dr='2017/03/28-now', f='Cloud Score+ cs_cdf < 0.6 -> 100; else 0',
	                 references=['wilson2016', 'pasquarella2023'])),
	111: (None, dict(index='CF', ft='CF(QA_PIXEL)', template='CF', sensor='Landsat', col='LANDSAT', m=30,
	                 tr='16-days', dr='1984/03/16-now', f='QA_PIXEL bit 3 (cloud) or bit 9 (medium or high cloud '
	                 'confidence) -> 100; else 0', references=['wilson2016', 'foga2017'])),
	# ERA5-Land, monthly (temperatures in K, precipitation in m of each month)
	112: (None, _climate('PRECIP', 'total_precipitation_sum', PRECIP, '[mm/month]', 0, 200, PRECIP_PALETTE,
	                     template='ERA5L', scale=1000)),
	113: (None, _climate('TMEAN', 'temperature_2m', ('Temperatura media del aire', 'Mean air temperature'), '[°C]',
	                     -10, 35, TEMP_PALETTE, template='ERA5L', offset=-273.15)),
	114: (None, _climate('TMIN', 'temperature_2m_min', ('Temperatura mínima del aire', 'Minimum air temperature'),
	                     '[°C]', -20, 30, TEMP_PALETTE, template='ERA5L', offset=-273.15)),
	115: (None, _climate('TMAX', 'temperature_2m_max', ('Temperatura máxima del aire', 'Maximum air temperature'),
	                     '[°C]', -5, 45, TEMP_PALETTE, template='ERA5L', offset=-273.15)),
	# TerraClimate, monthly (temperatures and water balance x 0.1, vapour pressure deficit x 0.01)
	116: (None, _climate('PRECIP', 'pr', PRECIP, '[mm/month]', 0, 200, PRECIP_PALETTE, template='TERRACLIMATE')),
	117: (None, _climate('TMIN', 'tmmn', ('Temperatura mínima del aire', 'Minimum air temperature'), '[°C]', -20, 30,
	                     TEMP_PALETTE, template='TERRACLIMATE', scale=0.1)),
	118: (None, _climate('TMAX', 'tmmx', ('Temperatura máxima del aire', 'Maximum air temperature'), '[°C]', -5, 45,
	                     TEMP_PALETTE, template='TERRACLIMATE', scale=0.1)),
	119: (None, _climate('PET', 'pet', ('Evapotranspiración de referencia', 'Reference evapotranspiration'),
	                     '[mm/month]', 0, 250, WATER_PALETTE, template='TERRACLIMATE', scale=0.1)),
	120: (None, _climate('AET', 'aet', ('Evapotranspiración real', 'Actual evapotranspiration'), '[mm/month]', 0, 150,
	                     WATER_PALETTE, template='TERRACLIMATE', scale=0.1)),
	121: (None, _climate('CWD', 'def', ('Déficit hídrico climático', 'Climatic water deficit'), '[mm/month]', 0, 200,
	                     WATER_PALETTE, template='TERRACLIMATE', scale=0.1)),
	122: (None, _climate('SOILM', 'soil', ('Humedad del suelo', 'Soil moisture'), '[mm]', 0, 300, SOIL_PALETTE,
	                     template='TERRACLIMATE', scale=0.1)),
	123: (None, _climate('VPD', 'vpd', ('Déficit de presión de vapor', 'Vapour pressure deficit'), '[kPa]', 0, 3,
	                     WATER_PALETTE, template='TERRACLIMATE', scale=0.01)),
	# CHIRPS v3, daily
	124: (None, _climate('PRECIP', 'precipitation', PRECIP, '[mm/day]', 0, 20, PRECIP_PALETTE, template='CHIRPS')),
})
# WorldClim 1.4: the 19 bioclimatic variables (band, Spanish and English names, unit, colour ramp, scale)
BIOCLIM = [
	('Temperatura media anual', 'Annual mean temperature', '[°C]', -10, 30, 0.1),
	('Oscilación diurna media', 'Mean diurnal range', '[°C]', 0, 20, 0.1),
	('Isotermalidad', 'Isothermality', '[%]', 0, 100, 1),
	('Estacionalidad de la temperatura (desviación típica)', 'Temperature seasonality (standard deviation)', '[°C]', 0,
	 15, 0.01),
	('Temperatura máxima del mes más cálido', 'Max temperature of the warmest month', '[°C]', 0, 45, 0.1),
	('Temperatura mínima del mes más frío', 'Min temperature of the coldest month', '[°C]', -30, 20, 0.1),
	('Oscilación anual de la temperatura', 'Temperature annual range', '[°C]', 0, 50, 0.1),
	('Temperatura media del trimestre más húmedo', 'Mean temperature of the wettest quarter', '[°C]', -20, 35, 0.1),
	('Temperatura media del trimestre más seco', 'Mean temperature of the driest quarter', '[°C]', -20, 35, 0.1),
	('Temperatura media del trimestre más cálido', 'Mean temperature of the warmest quarter', '[°C]', -20, 35, 0.1),
	('Temperatura media del trimestre más frío', 'Mean temperature of the coldest quarter', '[°C]', -20, 35, 0.1),
	('Precipitación anual', 'Annual precipitation', '[mm]', 0, 3000, 1),
	('Precipitación del mes más húmedo', 'Precipitation of the wettest month', '[mm]', 0, 500, 1),
	('Precipitación del mes más seco', 'Precipitation of the driest month', '[mm]', 0, 200, 1),
	('Estacionalidad de la precipitación (coeficiente de variación)', 'Precipitation seasonality (coefficient of '
	 'variation)', '[%]', 0, 150, 1),
	('Precipitación del trimestre más húmedo', 'Precipitation of the wettest quarter', '[mm]', 0, 1500, 1),
	('Precipitación del trimestre más seco', 'Precipitation of the driest quarter', '[mm]', 0, 500, 1),
	('Precipitación del trimestre más cálido', 'Precipitation of the warmest quarter', '[mm]', 0, 1500, 1),
	('Precipitación del trimestre más frío', 'Precipitation of the coldest quarter', '[mm]', 0, 1500, 1),
]
for i, (es, en, unit, lo, hi, scale) in enumerate(BIOCLIM, 1):
	EXTRA[124 + i] = (None, _climate(f'BIO{i:02d}', f'bio{i:02d}', (es, en), unit, lo, hi,
	                                 PRECIP_PALETTE if unit == '[mm]' else TEMP_PALETTE, template='WORLDCLIM',
	                                 band=f'bio{i:02d}', scale=scale))

# Drought: the Palmer Drought Severity Index of TerraClimate (band pdsi, x 0.01) and the SPEI of SPEIbase v2.11 (CSIC),
# of 1, 3, 6 and 12 months (a variable each, as the bioclimatic variables: SPEI1, SPEI3, SPEI6, SPEI12, from its bands
# SPEI_01_month...), monthly, without unit: negative dry, positive wet
DROUGHT_PALETTE = ['8c510a', 'bf812d', 'dfc27d', 'f6e8c3', 'f5f5f5', 'c7eae5', '80cdc1', '35978f', '01665e']
SPEIBASE = dict(CLIMATE_TYPE, sensor='SPEIbase', col='CSIC/SPEI/2_11', m=55660, tr='monthly',
                dr='1901/01/01-2024/12/31', scale=1, offset=0, pg='#35978f',
                references=['vicenteserrano2010', 'begueria2014'],
                notes={'ft': 'SPEIbase v2.11 (CSIC): the Standardised Precipitation-Evapotranspiration Index (SPEI, '
                             'Vicente-Serrano et al. 2010) of each month, 1901-2024, at 0.5° (some 55 km), from the '
                             'precipitation and the FAO-56 Penman-Monteith reference evapotranspiration of the CRU TS '
                             '(Beguería et al. 2014): the climatic water balance (precipitation - reference '
                             'evapotranspiration) of the last 1, 3, 6 or 12 months (SPEI1, SPEI3, SPEI6, SPEI12), '
                             'standardized with a log-logistic distribution: a number of standard deviations, without '
                             'unit. 0 is normal; below -1 dry, below -1.5 severely dry, below -2 extremely dry; above 1 '
                             'wet. The short scales (1, 3 months) follow the soil moisture and the vegetation, the long '
                             'ones (6, 12) the streams, reservoirs and groundwater. Its pixel of 55 km is for the '
                             'climate of a region: a small study area takes the value of the pixel it falls in. Licence '
                             'CC BY 4.0. No pixel filters.'})
PDSI_NOTES = {'ft': 'Palmer Drought Severity Index (Palmer, W. C., 1965, Meteorological drought, Research Paper No. 45, '
                    'U.S. Weather Bureau) of TerraClimate (Abatzoglou et al. 2018, who describe its computation): a monthly '
                    'index of the soil water balance of the month and the months before, from the precipitation, the '
                    'reference evapotranspiration and the water that the soil holds; without unit (band pdsi x '
                    '0.01). 0 is normal; -1 to -2 mild, -2 to -3 moderate, -3 to -4 severe and below -4 extreme '
                    'drought; positive values, wet. TerraClimate, 1/24° (some 4.6 km), 1958-2024. No pixel filters.'}
EXTRA.update({
	177: (None, _climate('PDSI', 'pdsi', ('Índice de severidad de sequía de Palmer', 'Palmer Drought Severity Index'),
	                     '[unitless]', -4, 4, DROUGHT_PALETTE, template='TERRACLIMATE', scale=0.01,
	                     notes=PDSI_NOTES)),  # cited as TerraClimate (Palmer 1965, its method, has no DOI)
	**{ref: (None, _climate(f'SPEI{n}', f'SPEI_{n:02d}_month', (f'SPEI de {n} mes{"es" if n > 1 else ""}',
	                                                             f'SPEI of {n} month{"s" if n > 1 else ""}'),
	                        '[unitless]', -2.5, 2.5, DROUGHT_PALETTE, template='SPEIBASE'))
	   for ref, n in ((178, 1), (179, 3), (180, 6), (181, 12))},
})

# Burn date: the day of the year when each pixel burned, from the monthly burned area products MCD64A1 (MODIS Terra and
# Aqua, 500 m, since 2000-11) and FireCCI51 (ESA Fire_cci, MODIS Terra 250 m, 2001-2020), band BurnDate (1 to 366; the
# unburned pixels, 0, and the flags, negative, have no data: sensors.PRODUCTS). Its only metric is the minimum: the
# first day it burned in the period. Earlier is yellow, later dark red.
BURNDATE_PALETTE = ['ffffb2', 'fed976', 'feb24c', 'fd8d3c', 'fc4e2a', 'e31a1c', 'b10026', '800026', '4d0013']
BURNDATE = {
	'type': 'Perturbaciones', 'type_en': 'Disturbances', 'type_fr': 'Disturbances', 'type_de': 'Disturbances',
	'vname': 'Fecha de quema', 'vname_en': 'Burn date', 'vname_fr': 'Burn date', 'vname_de': 'Burn date',
	'sensor': 'Modis', 'tr': 'monthly', 'unit': '[day of year]', 'scale': 1, 'offset': 0, 'minp': 1, 'maxp': 366,
	'pm': BURNDATE_PALETTE, 'pg': '#e31a1c', 'large_areas': True, 'ft': 'BurnDate',
	'metric': 'min',  # the only metric: the first day of the period when the pixel burned
	'axis': 'Burn date',  # title of the y axis of the charts, before the unit
	'notes': {
		'ft': 'Burn date: the day of the year (1 = 1 January) when each pixel burned, from a monthly burned area '
		      'product (band BurnDate): MCD64A1 v6.1 (MODIS Terra and Aqua, 500 m, since November 2000; Giglio et al. '
		      '2018) or FireCCI51 (ESA Fire_cci, MODIS Terra at 250 m, 2001-2020; Lizundia-Loiola et al. 2020). Only '
		      'the burned pixels have a value: the unburned ones (0) and the flags (unobserved, not burnable, water: '
		      'negative) have no data, so the maps show the burned area coloured by its date, and a series the mean day '
		      'of the burned pixels of each step (none where nothing burned). Its only metric is min, the first day '
		      'that the pixel burned in the period: give a period within one year (a year, a season), as a pixel can '
		      'burn again another year, and its day of the year is of its own year (over several years, temporal '
		      'annual with interannual min or max gives the first or last of the days of each year). The day is that '
		      'of the first detection, with an uncertainty of some days. No pixel filters.',
		'metric': 'it is the first day of the year of the period when the pixel burned (the minimum of the burn days '
		          'of its monthly images)',
		'filters': 'none: the product has its own; only the burned pixels have a value',
	},
}
EXTRA.update({
	182: (None, {'index': 'BURNDATE', 'template': 'BURNDATE', 'col': 'MODIS/061/MCD64A1', 'm': 500,
	             'dr': '2000/11/01-now', 'f': 'BurnDate (1-366; 0, unburned, and the flags have no data)',
	             'references': ['giglio2018']}),
	183: (None, {'index': 'BURNDATE', 'template': 'BURNDATE', 'col': 'ESA/CCI/FireCCI/5_1', 'm': 250,
	             'dr': '2001/01/01-2020/12/31', 'f': 'BurnDate (1-366; 0, unburned, and the flags have no data)',
	             'references': ['lizundialoiola2020']}),
})

# RdNBR: compares a period before and one after a fire (only burn_severity with index 'RdNBR'), with the severity
# classes of Miller & Thode 2007 (fire.RDNBR_SEVERITY); the formula is the NBR of each image: B8A and B12 in
# Sentinel-2 (as its dNBR and RBR; Howe et al. 2022 used B8), NIR and SWIR2 in Landsat, bands 2 and 7 of MODIS Terra and Aqua (Veraverbeke et al.
# 2010)
EXTRA.update({
	144: (4, {'index': 'RdNBR', 'ft': 'N(B8A,B12)', 'f': '(B8A - B12) / (B8A + B12)'}),  # Sentinel-2 (NBR_S2_NOTE)
	145: (3, {'index': 'RdNBR', 'ft': 'N(nir,swir2)', 'f': '(SR_B5 - SR_B7) / (SR_B5 + SR_B7)'}),  # Landsat
	146: (None, dict(RDNBR_MODIS, index='RdNBR', col='MODIS/061/MOD09GA', dr='2000/02/24-now')),  # MODIS Terra
	147: (None, dict(RDNBR_MODIS, index='RdNBR', col='MODIS/061/MYD09GA', dr='2002/07/04-now')),  # MODIS Aqua
})

# TWI: the topographic wetness index (Beven & Kirkby 1979) of MERIT Hydro, ln(a / tan β) from its bands elv and upa
# (formula TWI(elv,upa), computed as sensors.TWI says, on the grid of the data: see variable._twi); a fixed layer,
# without dates, of the theme Terrain
EXTRA[148] = (None, {
	'index': 'TWI', 'template': 'MERIT_HYDRO', 'ft': 'TWI(elv,upa)',
	'f': 'ln(a / max(tan(slope(elv)), 0.001)), a = max(upa × 10^6, pixel area) / sqrt(pixel area)',
	'references': ['beven1979', 'marthews2015', 'zevenbergen1987'],
	'vname': 'Índice topográfico de humedad', 'vname_en': 'Topographic wetness index',
	'vname_fr': 'Topographic wetness index', 'vname_de': 'Topographic wetness index', 'unit': '[unitless]',
	'minp': 4, 'maxp': 20, 'pm': SOIL_PALETTE,  # brown (dry) to teal (wet)
	'notes': {
		'ft': 'Topographic wetness index (TWI) of MERIT Hydro v1.0.1, 90 m (3 arc-seconds): how wet the soil tends to '
		      'be because of the relief alone, high in the valley bottoms and flats where the water of the slopes '
		      'above converges, low on the ridges and steep slopes. TWI = ln(a / tan β), with a the upstream drainage '
		      'area of each pixel (band upa, from the single flow directions, D8, of MERIT Hydro) per metre of '
		      'contour: at least the area of the pixel, divided by the square root of its area (Marthews et al. '
		      '2015); and β the slope of the hydrologically adjusted elevation (band elv, ee.Terrain.slope), with '
		      'tan β at least 0.001 on the flats (Marthews et al. 2015). D8 gives lower values on the hillslopes than '
		      'the indices of multiple flow directions. Computed on the grid of MERIT Hydro; on pixels more than twice '
		      'as big, the mean of the TWI of their 90 m pixels (the mean of the logarithms). Values from about 3.5 to '
		      '30, most land between 5 and 15; rivers and lakes are kept, and give the highest values. MERIT Hydro is '
		      'licensed under CC BY-NC 4.0 or ODbL 1.0. A fixed layer, without dates: maps, GeoTIFFs and statistics of '
		      'the region, but no time series, trends or comparisons; the period, metrics and pixel filters do not '
		      'apply.',
	},
})
# The ecoregions and biomes of RESOLVE Ecoregions 2017 (Dinerstein et al. 2017): categorical fixed layers, whose values
# are class codes (the ECO_ID of each ecoregion, the BIOME_NUM of each biome), with their tables of classes in classes of
# catalog.json (see monitoreo.categorical). The polygons are rasterized once, the ECO_ID of each pixel, and the biome
# comes from it with the table, so that both layers have the same boundaries.
CLASS_UNIT = '[class]'  # the unit of a categorical layer: its values are class codes, without a unit
RESOLVE = {
	'type': 'Ecosistemas', 'type_en': 'Ecosystems', 'type_fr': 'Ecosystems', 'type_de': 'Ecosystems',
	'sensor': 'RESOLVE', 'col': 'RESOLVE/ECOREGIONS/2017', 'm': 1000, 'tr': 'fixed',
	'dr': 'fixed layer, without dates (RESOLVE Ecoregions 2017)', 'unit': CLASS_UNIT, 'scale': 1, 'offset': 0,
	'pg': '#38a700', 'large_areas': True,
	'static': True,  # without dates: maps and their statistics, no time series, trends or comparisons
	'references': ['dinerstein2017'],
	'notes': {
		'ft': 'RESOLVE Ecoregions 2017 (Dinerstein et al. 2017): 846 terrestrial ecoregions and Rock and Ice in 14 '
		      'biomes, polygons rasterized by MonitorEO: the ECO_ID of the polygon of each pixel (reduceToImage with the '
		      'first feature; the pixels outside every polygon, e.g. the sea and the big lakes, have no data), and the '
		      'biome of each pixel from its ECO_ID with the table of classes of MonitorEO, so that both layers have the '
		      'same boundaries. Nominal pixel of 1 km (that of the downloads and statistics by default; maps are '
		      'rasterized at their own pixel, which does not make the boundaries more accurate); on pixels more than '
		      'twice as big, the majority class (mode) of its pixels of 1 km. Its values are class codes, not '
		      'quantities: maps with a legend of the classes, the area of each class (area_by_class), the majority '
		      'class over a region (region_stats), zones by class and conditions of where that keep or leave out some '
		      'classes (list_classes gives their codes); they are never interpolated nor averaged. Rock and Ice (ECO_ID '
		      '0) is the biome 99, a code of MonitorEO, as in the WWF terrestrial ecoregions of 2001 (in the data it has '
		      'BIOME_NUM 11, that of Tundra, with BIOME_NAME N/A). The biome of each ecoregion is that of the data: e.g. '
		      'ECO_ID 316 Godavari-Krishna mangroves is in biome 13, Deserts & Xeric Shrublands. A fixed layer, '
		      'without dates: maps, GeoTIFFs and statistics of the region, but no time series, trends or comparisons; '
		      'the period, metrics and pixel filters do not apply. Licence CC BY 4.0.',
	},
}
EXTRA.update({
	149: (None, {'index': 'ECOREGION', 'template': 'RESOLVE', 'ft': 'ECO_ID', 'band': 'ECO_ID', 'classes': 'ecoregions',
	             'f': 'ECO_ID of the polygon of each pixel (reduceToImage, first)', 'vname': 'Ecorregión',
	             'vname_en': 'Ecoregion', 'vname_fr': 'Ecoregion', 'vname_de': 'Ecoregion'}),
	150: (None, {'index': 'BIOME', 'template': 'RESOLVE', 'ft': 'BIOME_NUM', 'band': 'BIOME_NUM', 'classes': 'biomes',
	             'f': 'BIOME_NUM of the ECO_ID of each pixel (remap with the table of classes; Rock and Ice: 99)',
	             'vname': 'Bioma', 'vname_en': 'Biome', 'vname_fr': 'Biome', 'vname_de': 'Biome'}),
})

# The structure of the forest canopy: the canopy top height of 2020 of ETH (Lang et al. 2023, 10 m, from Sentinel-2 and
# GEDI; an image of the GEE Community Catalog) and the tree canopy cover of 2000 of Hansen et al. (2013, 30 m, from
# Landsat): fixed layers, without dates, like the DEM; of the theme Vegetation
CANOPY = dict(DEM, type='Estructura de la vegetación', type_en='Vegetation structure', type_fr='Vegetation structure',
              type_de='Vegetation structure', image_asset=True, large_areas=True, references=[], notes={})
EXTRA.update({
	188: (None, {
		'index': 'CANOPY_HEIGHT', 'template': 'CANOPY', 'sensor': 'ETH', 'col': 'users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1',  # pragma: allowlist secret
		'band': 'b1', 'm': 10, 'dr': 'fixed layer, without dates (2020)', 'pg': '#1b7837', 'ft': 'b1', 'f': 'b1 (m)',
		'references': ['lang2023'], 'vname': 'Altura del dosel', 'vname_en': 'Canopy height',
		'vname_fr': 'Canopy height', 'vname_de': 'Canopy height', 'unit': '[m]', 'minp': 0, 'maxp': 30,
		'pm': ['ffffe5', 'f7fcb9', 'd9f0a3', 'addd8e', '78c679', '41ab5d', '238443', '006837', '004529'],
		'notes': {'ft': 'Global canopy height of 2020 of ETH Zurich (Lang et al. 2023), 10 m: the height of the top of '
		                'the canopy, in metres, estimated by a deep learning model from the Sentinel-2 images of 2020, '
		                'trained with the canopy heights of the GEDI lidar (an image of the GEE Community Catalog, '
		                'users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1; its standard deviation is '
		                'users/nlang/ETH_GlobalCanopyHeightSD_2020_10m_v1). An estimate, not a measurement: its errors '
		                'grow with the height of the trees and on steep slopes, and gaps smaller than its pixel are not '
		                'seen. On pixels more than twice as big as those of the data, the mean of its pixels of 10 m. A '
		                'fixed layer, without dates: maps, GeoTIFFs and statistics of the region (e.g. by bands of '
		                'altitude with zones, or as a condition of where), but no time series, trends or comparisons; the '
		                'period, metrics and pixel filters do not apply. Licence CC BY 4.0.'}}),
	189: (None, {
		'index': 'TREE_COVER', 'template': 'CANOPY', 'sensor': 'Hansen', 'col': 'UMD/hansen/global_forest_change_2025_v1_13',
		'band': 'treecover2000', 'm': 30, 'dr': 'fixed layer, without dates (2000)', 'pg': '#238b45',
		'ft': 'treecover2000', 'f': 'treecover2000 (%)', 'references': ['hansen2013'],
		'vname': 'Cobertura arbórea', 'vname_en': 'Tree cover', 'vname_fr': 'Tree cover', 'vname_de': 'Tree cover',
		'unit': '[%]', 'minp': 0, 'maxp': 100,
		'pm': ['ffffe5', 'f7fcb9', 'd9f0a3', 'addd8e', '78c679', '41ab5d', '238443', '006837', '004529'],
		'notes': {'ft': 'Tree canopy cover of the year 2000 of the Global Forest Change of Hansen et al. (2013), '
		                'version 1.13 (2000-2025), 30 m, from Landsat: the % of the pixel covered by the canopy of the '
		                'vegetation taller than 5 m (band treecover2000 of UMD/hansen/global_forest_change_2025_v1_13). '
		                'Water (the sea, lakes) is 0 %, not masked: leave it out with where (e.g. a mask of land cover) '
		                'when the mean of a region matters. '
		                'It is the cover of 2000: the losses since then are in its band lossyear (the year of the loss, '
		                '1 to 25 for 2001 to 2025), which can be computed with image and band. On pixels more than twice '
		                'as big as those of the data, the mean of its pixels of 30 m. A fixed layer, without dates: maps, '
		                'GeoTIFFs and statistics of the region, but no time series, trends or comparisons; the period, '
		                'metrics and pixel filters do not apply. Licence CC BY 4.0.'}}),
})

# The land surface temperature of the night: that of MODIS Terra and Aqua (their band LST_Night_1km, with its own QA,
# QC_Night: the field product names its filters in sensors.PRODUCTS) and that of ECOSTRESS (Hook & Hulley 2022), 70 m,
# from the International Space Station, which passes at any hour: only its images between 22 h and 4 h of local solar
# time (field hours), night all the year in the mid latitudes; few of its images are of the day, too few for series
NIGHT_LST_F = ' of the night'
NIGHT_LST = {'index': 'LST_NIGHT', 'vname': 'Temperatura superficial nocturna', 'vname_en': 'Night land surface temperature',
             'vname_fr': 'Night land surface temperature', 'vname_de': 'Night land surface temperature'}
EXTRA.update({
	190: (15, dict(NIGHT_LST, ft='LST_Night_1km', f='LST_Night_1km', QA='QC_Night',
	               product='MODIS/061/MOD11A1#night', notes={
		'ft': 'Land surface temperature of the night of MODIS Terra (MOD11A1 v6.1, band LST_Night_1km, about 22:00 '
		      'local solar time until 2021 and earlier every year since, as Terra left its orbit), 1 km, in °C; only the pixels and nights whose quality flag states an error of 1 °C or less (QC_Night bits 0-1 = 0, or bits 0-1 = 1 with bits 6-7 = 0): the others have no data, also under a clear sky, most often in winter and, with the snow filter (on by '
		      'default), without snow that day in MOD10A1. Cold air pools in '
		      'valleys and hollows at night: the night LST shows the inversions and the cold refuges.'})),
	191: (16, dict(NIGHT_LST, ft='LST_Night_1km', f='LST_Night_1km', QA='QC_Night',
	               product='MODIS/061/MYD11A1#night', notes={
		'ft': 'Land surface temperature of the night of MODIS Aqua (MYD11A1 v6.1, band LST_Night_1km, about 2:00 '
		      'local solar time until 2022 and later every year since, as Aqua left its orbit), 1 km, in °C; only the pixels and nights whose quality flag states an error of 1 °C or less (QC_Night bits 0-1 = 0, or bits 0-1 = 1 with bits 6-7 = 0): the others have no data, also under a clear sky, most often in winter and, with the snow filter (on by '
		      'default), without snow that day in MYD10A1.'})),
	192: (15, dict(NIGHT_LST, sensor='ECOSTRESS', col='NASA/ECOSTRESS/L2T_LSTE/V2', m=70, tr='irregular',
	               dr='2018/07/09-now', ds='7/9/18', ft='LST', f='LST (K) - 273.15', QA='cloud, water', scale=1,
	               offset=-273.15, hours=[22, 4], large_areas=False, pg='#3f007d',
	               references=['hulley2022', 'fisher2020'], notes={
		'ft': 'Land surface temperature of ECOSTRESS (ECO_L2T_LSTE v002, Hook & Hulley 2022), 70 m, in °C, from the '
		      'International Space Station, whose orbit passes over a place at a different hour each time: only '
		      'the images between 22 h and 4 h of local solar time (the hour of the image plus the longitude of the '
		      'centre of its tile / 15), night all the year in the mid latitudes, so that the values of different '
		      'hours are not mixed; the images of the day are few (in Sierra Nevada, 2 to 8 a year in 2018-2025). '
		      'Its pixels: without clouds (band cloud) nor water (band water), and LST between 150 and 400 K. '
		      'Irregular revisit: a few nights a month; use monthly or annual steps. Cold air pools in valleys and '
		      'hollows at night: the night LST shows the inversions and the cold refuges at 70 m.'})),
})

# The daily NDWI and LSWI of MODIS: those of the 8-day MOD09A1 and MYD09A1 (entries 169 to 172, the same bands and
# formulas) from the daily surface reflectance of Collection 6.1 of Terra and Aqua (MOD09GA, MYD09GA), with the pixel
# filters of their band state_1km (sensors.PRODUCTS, the same bits as StateQA) and the view zenith angle of their band
# SensorZenith (sensors.VIEW_ZENITH: by default, only the pixels seen at 40° or less). The NDWI of MODIS without
# collection stays that of MOD09A1 (DEFAULT_COLLECTIONS), and the LSWI that of MOD09A1, the first one of the catalog
DAILY_MODIS_F = (' MODIS daily surface reflectance at 500 m (Terra MOD09GA since 2000-02-24, Aqua MYD09GA since '
                 '2002-07-04, v6.1): every observation of each day, not the best of 8 days, so more images and more '
                 'noise. Pixel filters of its band state_1km: clouds (cloud state cloudy or mixed, cloud shadow, '
                 'internal cloud flag), water (land/water flag, with the water seen by Landsat), snow (internal snow mask) and high '
                 'aerosols; and the view zenith angle of its band SensorZenith (quality view_zenith, 40° by default): '
                 'the pixels seen far from the nadir are larger (up to about 2 x 4.8 km at the edge of the swath) and '
                 'look through more atmosphere.')


def _daily_modis(base, index, col, start, what):
	"""The entry of the daily INDEX (NDWI or LSWI) of MODIS of the collection COL (images since START), copied from
	BASE (its 8-day entry), with the text WHAT of its formula."""
	terra = col.endswith('MOD09GA')
	return (base, {'template': 'DAILY_MODIS', 'index': index, 'col': col, 'tr': 'daily', 'dr': f"{start.replace('-', '/')}-now",
	               'ds': start.replace('-', '/'), 'de': 'now', 'QA': 'state_1km',
	               **{f'{f}_bandQA': 'state_1km' for f in ('clouds', 'water', 'snow', 'aerosols')},
	               'notes': {'ft': what + DAILY_MODIS_F + (' The NDWI and the LSWI of MODIS without collection are '
	                                                       'those of the 8-day MOD09A1.' if terra else '')}})


EXTRA.update({
	193: _daily_modis(169, 'NDWI', 'MODIS/061/MOD09GA', '2000-02-24', 'Daily NDWI of Gao (1996), (NIR - SWIR) / (NIR + SWIR) '
	                  'with band 2 (841-876 nm) and band 5 (1230-1250 nm), of Terra: the water of the vegetation, as '
	                  'the daily MODIS/MOD09GA_006_NDWI of Collection 6 (which ends in 2023-02), from Collection 6.1.'),
	194: _daily_modis(169, 'NDWI', 'MODIS/061/MYD09GA', '2002-07-04', 'Daily NDWI of Gao (1996), (NIR - SWIR) / (NIR + SWIR) '
	                  'with band 2 (841-876 nm) and band 5 (1230-1250 nm), of Aqua: the water of the vegetation.'),
	195: _daily_modis(171, 'LSWI', 'MODIS/061/MOD09GA', '2000-02-24', 'Daily LSWI of Xiao et al. (2004), (NIR - SWIR) / (NIR + '
	                  'SWIR) with band 2 (841-876 nm) and band 6 (1628-1652 nm), of Terra: the water of the vegetation '
	                  'and the soil.'),
	196: _daily_modis(171, 'LSWI', 'MODIS/061/MYD09GA', '2002-07-04', 'Daily LSWI of Xiao et al. (2004), (NIR - SWIR) / (NIR + '
	                  'SWIR) with band 2 (841-876 nm) and band 6 (1628-1652 nm), of Aqua: the water of the vegetation '
	                  'and the soil.'),
})

TEMPLATES = {'NBR': NBR, 'RBR': dict(NBR, **RBR), 'RdNBR': dict(NBR, **RDNBR), 'SCF': SCF, 'SCD': SCD, 'SMOD': SMOD, 'ELEVATION': DEM, 'SLOPE': DEM, 'ASPECT': ASPECT, 'CF': CF,
             'ERA5L': ERA5L, 'TERRACLIMATE': TERRACLIMATE, 'CHIRPS': CHIRPS, 'WORLDCLIM': WORLDCLIM,
             'MERIT_HYDRO': MERIT_HYDRO, 'RESOLVE': RESOLVE, 'SPEIBASE': SPEIBASE, 'BURNDATE': BURNDATE,
             'CANOPY': CANOPY, 'LST_NIGHT': {}, 'DAILY_MODIS': {}}  # fields of EXTRA
# the NBR, RBR and RdNBR of Sentinel-2: why B8A and B12, and that the values of earlier versions changed (a note of
# its formula, ft, with those of their template)
for _ref in (102, 103, 144):
	_changes = EXTRA[_ref][1]
	_changes['notes'] = dict(TEMPLATES[_changes['index']]['notes'], ft=RBR_S2_NOTE if _ref == 103 else NBR_S2_NOTE)

# The units of the catalog (as shown) in UDUNITS (the units of the CF conventions, read by cf-units, xarray, R units),
# for the files: '1' is dimensionless. ET is a total of 8 days (8 kg m-2 per 8 days = 1 kg m-2 per day);
# its sum, and that of LE, are totals (see RATE): 1 kg m-2 of water is 1 mm.
UDUNITS = {
	'[unitless]': '1',
	'[°C]': 'degC',
	'[kg/m²/8 days]': 'kg m-2 (8 day)-1',
	'[J/m²/day]': 'J m-2 day-1',
	'[kg/m²]': 'kg m-2',  # the sum of ET
	'[J/m²]': 'J m-2',  # the sum of LE
	'[mg m⁻³]': 'mg m-3',
	'[%]': '%',  # the snow cover frequency (UDUNITS percent)
	'[days]': 'day',  # the snow cover days
	'[day of year]': 'day',  # the snow melt-out day: days since the 31 December before (1 = 1 January)
	'[m]': 'm',  # the elevation
	'[°]': 'degree',  # the slope, an angle (UDUNITS arc_degree)
	'[mm]': 'mm',  # the soil moisture, the precipitation of the bioclimatic variables
	'[mm/month]': 'mm month-1',  # monthly precipitation and water balance
	'[mm/day]': 'mm day-1',  # daily precipitation
	'[kPa]': 'kPa',  # the vapour pressure deficit
	# the yearly gross and net primary production of MODIS (MOD17A3HGF): kg of carbon per m² and year; UDUNITS has no unit
	# of carbon (C is the coulomb), so it is said in the name of the variable, as the CF conventions do
	'[kg C/m²/year]': 'kg m-2 year-1',
	# the class codes of a categorical layer (ECOREGION, BIOME): no unit, not even 1 (dimensionless), as the flag values
	# of the CF conventions, whose meaning is in their flag_values and flag_meanings, not in a units attribute; the
	# files say what each code is (the classes in the README and the metadata of the GeoTIFF), and give no unit
	CLASS_UNIT: '',
}
NO_UDUNITS = (CLASS_UNIT,)  # the units of the catalog without a UDUNITS name, on purpose (see UDUNITS)

RGB_UNIT = '[unitless]'  # the true colour of the images: surface reflectance (see sensors.RGB)

# A unit written in UDUNITS (that of the data of Earth Engine outside the catalog, given by the user: 'mm', 'degC',
# 'kg m-2', 'mm day-1', 'W m-2', '1'): letters, digits, spaces and . ^ ( ) * / % + -
UDUNITS_TEXT = re.compile(r'[A-Za-z0-9 ._^()*/%+-]+')

_catalog = None


# the variables whose sum over the images of a period is a total in the panels (the QGIS plugin and the Earth Engine app
# offer the metric Sum only for them): the evapotranspiration, the precipitation and the fluxes of the water balance of
# TerraClimate. The sum of the others, a state (soil water, NDVI, temperature), means nothing
SUMMED = ('ET', 'PRECIP', 'PET', 'AET', 'CWD')


def is_summed(entry):
	"""Whether the panels offer the metric Sum for the variable ENTRY (of the catalog, not data by their ID)."""
	return not entry.get('custom') and entry.get('index') in SUMMED


def custom_unit(unit):
	"""The unit of the data of Earth Engine outside the catalog, whose unit UNIT is in UDUNITS ('mm', '1'), as the
	results give it: in UDUNITS, without the brackets of the units of the catalog ('mm'; '[unitless]' if
	dimensionless, as in the catalog), so that udunits keeps it."""
	unit = str(unit or '').strip()
	return '[unitless]' if unit == '1' else unit


# A rate per month or per day, whose sum is a total: in the catalog ('[mm/month]', '[mm/day]') and in UDUNITS (the
# data of Earth Engine outside the catalog: 'mm month-1', 'mm day-1'); in UDUNITS also per period of its images, the
# total of N days of each one ('mm (5 day)-1' of CHIRPS PENTAD, 'kg m-2 (8 day)-1' of an 8-day product, written
# '/N days' too) and 'd-1'. In the catalog, the ET of MODIS ('[kg/m²/8 days]') and its LE ('[J/m²/day]') too: their sum
# counts the days of each image (sensors.image_days).
RATE = re.compile(r'^(\[)(.+?)(?:/(?:month|day|\d+ days)| (?:month|day)-1)(\])$')
RATE_UDUNITS = re.compile(r'^()(.+?)(?:/(?:month|day|d|\d+ ?days?|\(\d+ ?days?\))| '
                          r'(?:month|day|d|\(\d+ ?days?\))-1)()$')


CV_UNIT = '[%]'  # the coefficient of variation (composite.CV): 100 × the standard deviation / the mean
# the statistics over each feature of a region of services.region_stats by default (any metric of composite.METRICS)
REGION_STATS = ('mean', 'std', 'cv', 'min', 'p5', 'p50', 'p95', 'max')
# and with zones (region_stats with zones), also the percentiles 25 and 75: the band of the chart of the median of each
# zone, as in the QGIS plugin and the Earth Engine app
REGION_STATS_ZONES = ('mean', 'std', 'cv', 'min', 'p5', 'p25', 'p50', 'p75', 'p95', 'max')


def is_cv(*metrics):
	"""Whether any of METRICS (a metric of the images, between the years or over a region) is the coefficient of
	variation, whose values are in %."""
	return any(str(m or '').strip().lower() == 'cv' for m in metrics)


def unit_of(unit, metric=None, interannual=None, stat=None):
	"""The unit of a variable whose unit is UNIT (of the catalog, or in UDUNITS of the data of Earth Engine outside it)
	when its images are aggregated with METRIC (and between the years with INTERANNUAL, if they are), and then over a
	region with STAT: the coefficient of variation ('cv') of any of them is in % ('[%]'; '%' in UDUNITS); the sum of a
	rate per month or per day ('[mm/month]', e.g. the annual precipitation; 'mm month-1' in UDUNITS) or per the days of
	each image ('[kg/m²/8 days]', 'mm (5 day)-1') is a total ('[mm]', '[kg/m²]', 'mm'); the other metrics keep it."""
	text = str(unit or '')
	if is_cv(metric, interannual, stat):
		return CV_UNIT if text.startswith('[') else '%'
	m = (RATE if text.startswith('[') else RATE_UDUNITS).match(text)
	return f'{m.group(1)}{m.group(2)}{m.group(3)}' if m and str(metric or '').lower() == 'sum' else unit


def udunits(unit, per_year=False):
	"""The unit UNIT of the catalog (e.g. '[°C]') in UDUNITS ('degC'; PER_YEAR: 'degC year-1'), or '' if unknown.
	The units of the data of Earth Engine outside the catalog are already in UDUNITS, without brackets (see
	custom_unit): 'mm day-1' is 'mm day-1'."""
	text = str(unit or '').replace('º', '°').strip()
	u = UDUNITS.get(text, '')
	if not u and not text.startswith('[') and UDUNITS_TEXT.fullmatch(text):
		u = text
	if per_year and u:
		return 'year-1' if u == '1' else f'{u} year-1'
	return u


def load():
	"""The whole catalog: fields, collections (date ranges) and variables."""
	global _catalog
	if _catalog is None:
		with open(CATALOG, encoding='utf-8') as f:
			_catalog = json.load(f)
	return _catalog


# Themes: the menus of the tools with one (the QGIS plugin, the Earth Engine app), where the user chooses a theme and
# then sees its variables and its analyses. Every variable of the catalog is in one theme (tests check it), and so is
# every analysis of one kind of variable ('analyses': burn_severity for the fires); the general analyses (maps, time
# series, trends, comparisons, exports) are in every theme with variables with dates. A new kind of variable or
# analysis (e.g. species distribution models) gets its theme here, with its variables and analyses, in every menu.
THEMES = [
	{'key': 'vegetation', 'en': 'Vegetation', 'es': 'Vegetación', 'indices': ['NDVI', 'EVI', 'LAI', 'CLre', 'CLreB7', 'WAVI', 'MSAVI2', 'GPP', 'NPP', 'TCB', 'TCG', 'TCW',
	                                                          'CANOPY_HEIGHT', 'TREE_COVER']},
	{'key': 'water', 'en': 'Water', 'es': 'Agua', 'indices': ['NDWI', 'LSWI', 'MSI', 'Chl-a', 'NDCI']},
	{'key': 'snow', 'en': 'Snow', 'es': 'Nieve', 'indices': ['NDSI', 'SCF', 'SCD', 'SMOD']},
	{'key': 'fire', 'en': 'Fire', 'es': 'Incendios', 'indices': ['NBR', 'RBR', 'RdNBR', 'BURNDATE'], 'analyses': ['burn_severity']},
	{'key': 'energy', 'en': 'Energy and temperature', 'es': 'Energía y temperatura',
	 'indices': ['LST', 'LST_NIGHT', 'ALBEDO', 'ET', 'LE']},
	{'key': 'atmosphere', 'en': 'Atmosphere', 'es': 'Atmósfera', 'indices': ['ARSL', 'CF']},
	{'key': 'climate', 'en': 'Climate', 'es': 'Clima',
	 'indices': ['PRECIP', 'TMEAN', 'TMIN', 'TMAX', 'PET', 'AET', 'CWD', 'SOILM', 'VPD', 'PDSI', 'SPEI1', 'SPEI3', 'SPEI6',
	             'SPEI12']
	            + [f'BIO{i:02d}' for i in range(1, 20)]},
	{'key': 'terrain', 'en': 'Terrain', 'es': 'Relieve', 'indices': ['ELEVATION', 'SLOPE', 'ASPECT', 'TWI']},
	{'key': 'ecosystems', 'en': 'Ecosystems', 'es': 'Ecosistemas', 'indices': ['ECOREGION', 'BIOME']},
]

# The themes of the menus for the data of Earth Engine outside the catalog (no variables of it): any image or collection
# of images by its ID, and the datasets of the GEE Community Catalog by its own themes (monitoreo.community). The
# general analyses (maps, series, trends, comparisons, exports) are in both; series, trends and comparisons only for
# collections with dates (monitoreo.assets).
OTHER_THEMES = [
	{'key': 'earth_engine', 'en': 'Earth Engine data (by its ID)', 'es': 'Datos de Earth Engine (por su ID)',
	 'help': 'any image or collection of images of Earth Engine by its ID: describe it (its bands, units and dates), '
	         'then compute it with its ID as a collection or an image, and its band'},
	{'key': 'community', 'en': 'GEE Community Catalog', 'es': 'Catálogo de la comunidad de GEE',
	 'help': 'the datasets of the GEE Community Catalog by its own themes: list its themes and their datasets, describe '
	         'one, then compute it with its ID as a collection or an image, and its band'},
]  # 'help' in the words of every tool (no function or argument of one of them): the command line and R show it too


def classes_table(key):
	"""The table of classes KEY of catalog.json ('ecoregions' or 'biomes'; see monitoreo.categorical): {'name',
	'dataset', 'property', 'fields', 'group', 'notes', 'classes': {code: [values of its fields]}}."""
	return load()['classes'][key]


def biomes(lang='en'):
	"""The biomes of RESOLVE Ecoregions 2017 (the classes of BIOME): [{'code', 'name' (in Spanish with LANG 'es'),
	'colour'}], from the lowest code; Rock and Ice is 99, a code of MonitorEO (in the data, the ECO_ID 0 has BIOME_NUM
	11, that of Tundra, with BIOME_NAME N/A)."""
	t = classes_table('biomes')
	out = []
	for code, values in sorted(t['classes'].items(), key=lambda x: int(x[0])):
		row = dict(zip(t['fields'], values))
		out.append({'code': int(code), 'name': (row.get('name_es') if lang == 'es' else None) or row['name'],
		            'colour': row['colour']})
	return out


def ecoregions_of_biome(code):
	"""The ECO_IDs of the ecoregions of the biome CODE (as the table of classes gives them, those of the data; 99, Rock
	and Ice, is the ECO_ID 0), from the lowest: the polygons of a biome are those of these ECO_IDs (not those of its
	BIOME_NUM, which for Rock and Ice is 11)."""
	t = classes_table('ecoregions')
	i = t['fields'].index('group')
	return sorted(int(eco) for eco, values in t['classes'].items() if int(values[i]) == int(code))


def theme_of(index):
	"""The theme (see THEMES) of the variable INDEX, or None if it has none."""
	return next((t for t in THEMES if index in t['indices']), None)


def variables():
	"""Entries of the catalog, with FIXES applied, and those of EXTRA, each with the key of its theme (see THEMES)."""
	entries = [dict(e, **FIXES.get(e['ref'], {})) for e in load()['variables']]
	by_ref = {e['ref']: e for e in entries}
	extra = []
	for ref, (base, changes) in EXTRA.items():
		if base is not None and base not in by_ref:
			continue
		changes = dict(changes)
		template = TEMPLATES[changes.pop('template', changes['index'])]
		extra.append(dict(by_ref[base] if base is not None else {}, **dict(template, **changes), ref=ref))
	return [dict(e, theme=(theme_of(e['index']) or {}).get('key')) for e in entries + extra]


# refs of entries that left the catalog because they computed the same as another one, {ref: that of the other}: the results
# and the parameters that cite them still work, and no list shows them. Ref 30 was the same band of the same collection as
# ref 15 (the LST of MODIS Terra), with the same pixel filters, whatever its note said (core.js: the same)
SAME_REFS = {30: 15}


def ref_of(ref):
	"""The ref of the entry of the catalog that REF names: itself, or the one that computes the same (SAME_REFS)."""
	return SAME_REFS.get(int(ref), int(ref))


def name_key(name):
	"""NAME (of a variable or a sensor) as the catalog compares it: in lower case and without spaces ('MERIT Hydro',
	'merit hydro' and 'MERITHydro' are the same sensor)."""
	return str(name).lower().replace(' ', '')


# the collection of a variable without collection when the first one of the catalog has ended: the NDWI of MODIS of
# the daily reflectance of Collection 6 (MODIS/MOD09GA_006_NDWI, ref 29) ends on 2023-02-17, so it is that of the 8-day
# reflectance of Collection 6.1 of Terra (ref 169), with the same bands; ref 29 by its collection (core.js: the same)
DEFAULT_COLLECTIONS = {('ndwi', 'modis'): 'MODIS/061/MOD09A1'}


# other names of the variables of the catalog: the same formula under another name in the literature. The normalized
# difference of the near infrared and SWIR1 is the LSWI (Xiao et al. 2004) here, the NDMI of Wilson & Sader (2002,
# https://doi.org/10.1016/S0034-4257(01)00318-2) and the NDII of Hardisky et al. (1983) (core.js: the same)
OTHER_NAMES = {'NDMI': 'LSWI', 'NDII': 'LSWI'}
# those names in full, in English and in Spanish, and the words that people write beside a name (see _named)
OTHER_TITLES = {'NDMI': ('Normalized Difference Moisture Index', 'Índice de humedad de diferencia normalizada'),
                'NDII': ('Normalized Difference Infrared Index', 'Índice infrarrojo de diferencia normalizada')}
BESIDE = {'the', 'of', 'el', 'la', 'de', 'del', 'con', 'with', 'from', 'index', 'indice', 'landsat', 'sentinel', 'sentinel2',
          's2', '2', 'modis'}


def other_names(index):
	"""The other names of the variable INDEX in the literature: ['NDMI', 'NDII'] of the LSWI."""
	return [name for name, i in OTHER_NAMES.items() if name_key(i) == name_key(index)]


def sensors_text(index, listed, collection=None):
	"""The sensors of the variable INDEX, for the error of a call without its sensor: 'ERA5-Land, TerraClimate, CHIRPS',
	and that COLLECTION, if given, is not one of its collections (else it says the sensor: only_sensor); of a variable
	that is not in the catalog, the closest ones, or what gives the list of variables (LISTED)."""
	index = _named(index) or index
	found = dict.fromkeys(e['sensor'] for e in variables() if name_key(e['index']) == name_key(index))
	near = [] if found else closest(index)
	no = ''
	if collection and found:
		ids = ', '.join(dict.fromkeys(e['col'] for e in variables() if name_key(e['index']) == name_key(index)))
		no = f' (the catalog has no {index} of the collection {collection}; it has {ids})'
	return ', '.join(found) + no or (f"it is not in the catalog; the closest ones: {'; '.join(near)}" if near else
	                            f'it is not in the catalog ({listed} gives its variables)')


def only_sensor(index, collection=None):
	"""The sensor of the variable INDEX of the catalog when it has only one (SPEI12: SPEIbase), or when COLLECTION, one of
	its collections, has only one (CF of MODIS/061/MYD09GA: Modis): the one that a call without it means. None if it has
	several, or is not in the catalog."""
	entries = [e for e in variables() if name_key(e['index']) == name_key(index)] if index else []
	found = {e['sensor'] for e in entries if e['col'] == collection} or {e['sensor'] for e in entries}
	return next(iter(found)) if len(found) == 1 else None


def _named(name):
	"""The variable of the catalog whose other name (OTHER_NAMES) is NAME, or None: its letters or its name in full
	(OTHER_TITLES), also with the word index or the sensor beside it ('NDMI Landsat', 'NDMI index')."""
	def key(text):
		return {'normalized' if w == 'normalised' else w for w in _words(text)} - BESIDE
	wanted = key(name)
	return next((i for other, i in OTHER_NAMES.items()
	             if name_key(other) == name_key(name) or wanted in [key(t) for t in (other, *OTHER_TITLES[other])]), None)


def find(index, sensor=None, collection=None, ref=None):
	"""Entry of the catalog of a variable: by REF, or by INDEX (e.g. 'NDVI') and SENSOR ('Sentinel-2', 'Landsat',
	'Modis') and, when several collections have them (e.g. MOD13Q1 and MYD13Q1), COLLECTION. Without COLLECTION
	the one of DEFAULT_COLLECTIONS (the NDWI of MODIS), else the first entry of the catalog. Names are case insensitive, and their spaces do not matter (name_key)."""
	entries = variables()
	if ref is not None:
		for e in entries:
			if e['ref'] == ref_of(ref):
				return e
		raise KeyError(f'no entry with ref {ref} in the catalog of MonitorEO')
	low = name_key
	matches = [e for e in entries if low(e['index']) == low(index)
	           and (sensor is None or low(e['sensor']) == low(sensor))
	           and (collection is None or e['col'] == collection)]
	if not matches:
		options = sorted({f"{e['index']} ({e['sensor']})" for e in entries if low(e['index']) == low(index)})
		near = [] if options else closest(index, sensor)
		same = None if options else _named(index)
		tell = f"Options: {', '.join(options)}" if options else \
			f'It is the {same} of the catalog, the same formula with another name: {near[0]}' if same else \
			(f"The closest ones: {'; '.join(near)}. For the others, see" if near else 'See') + \
			' the list of variables (list_variables; command line: monitoreo list)'
		given = (f' with sensor {sensor}' if sensor else '') + (f' and collection {collection}' if collection else '')
		raise KeyError(f"{index}{given} "
		               f"is not in the catalog of MonitorEO. {tell}" + _modis_hint(index, sensor))
	if collection is None and len(matches) > 1:  # the default of a variable whose first collection has ended
		default = DEFAULT_COLLECTIONS.get((low(matches[0]['index']), low(matches[0]['sensor'])))
		return next((e for e in matches if e['col'] == default), matches[0])
	return matches[0]


def _words(text):
	"""The words of TEXT in lower case, without accents."""
	text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii').lower()
	return re.findall(r'[a-z0-9]+', text)


def closest(name, sensor=None, limit=5):
	"""The variables closest to NAME, which is not one of the catalog, the closest first, at most LIMIT: ['Chl-a (Modis,
	Sentinel-2): Chlorophyll-a concentration', ...]. Those with the words of NAME in their name, in English or in
	Spanish, with or without accents and also with a typo ('Clorofila', 'clorofla', 'surface temperature'), or with a
	similar index ('NVDI'); those of SENSOR first. [] if none is close. Another name of a variable (OTHER_NAMES) gives
	only that variable: the NDMI is the LSWI, and not the NDWI, however similar its letters."""
	same = _named(name)
	if same:
		mine = [e for e in variables() if e['index'] == same]
		sensors = ', '.join(dict.fromkeys(e['sensor'] for e in mine))
		return [f"{same} ({sensors}): {mine[0].get('vname_en') or mine[0].get('vname')}"]
	wanted = _words(name)
	wanted = [w for w in wanted if len(w) > 1] or wanted  # 'clorofila a': the a alone says nothing
	if not wanted:
		return []
	found = {}
	for e in variables():
		mine, its = ''.join(wanted), ''.join(_words(e['index']))
		score = 0.95 if sorted(mine) == sorted(its) else difflib.SequenceMatcher(None, mine, its).ratio()  # NVDI: NDVI
		score = score if score >= 0.6 else 0
		for lang in ('vname_en', 'vname'):
			words = _words(e.get(lang) or '')
			# each word of NAME by its most similar one of the variable (its beginning is enough: 'temp'), and among those
			# that have them all, the shortest name first
			each = [max((1.0 if len(w) > 3 and x.startswith(w) else difflib.SequenceMatcher(None, w, x).ratio()
			             for x in words), default=0) for w in wanted]
			mean = sum(each) / len(each)
			if mean >= 0.8:
				score = max(score, mean - 0.01 * len(words))
		if score:
			row = found.setdefault(e['index'], {'score': 0, 'sensors': [], 'name': e.get('vname_en') or e.get('vname')})
			row['score'] = max(row['score'], score)
			if e['sensor'] not in row['sensors']:
				row['sensors'].append(e['sensor'])
	key = name_key(sensor or '')
	order = sorted(found.items(), key=lambda x: (bool(key) and key not in map(name_key, x[1]['sensors']), -x[1]['score']))
	return [f"{index} ({', '.join(row['sensors'])}): {row['name']}" for index, row in order[:limit]]


# the satellites and products of MODIS that are not sensors of the catalog: Terra (MOD...) and Aqua (MYD...) are both
# sensor Modis, told apart by their collections
MODIS_NAMES = ('terra', 'aqua', 'mod', 'myd', 'modisterra', 'modisaqua', 'terramodis', 'aquamodis')


def _modis_hint(index, sensor):
	"""What to give instead of SENSOR when it names Terra or Aqua (or a MOD... or MYD... product) for the variable
	INDEX: sensor Modis (Terra, the first collection, by default) and, for Aqua, its collection ('' otherwise)."""
	key = name_key(sensor or '')
	if not key or not (key in MODIS_NAMES or key.startswith(('mod0', 'mod1', 'myd0', 'myd1'))):
		return ''
	cols = [e['col'] for e in variables() if name_key(e['index']) == name_key(index) and e['sensor'] == 'Modis']
	aqua = [c for c in cols if '/MYD' in c]
	text = '. MODIS of Terra and of Aqua are both sensor Modis'
	if not cols:
		return text + f' (and {index} has no MODIS entry)'
	default = DEFAULT_COLLECTIONS.get((name_key(index), 'modis'))
	text += f' (by default {default if default in cols else cols[0]})'
	return text + (f'; for Aqua give also its collection: {", ".join(aqua)} (command line: --collection; the other '
	               'tools: collection)' if aqua else f'; {index} of MODIS has no collection of Aqua')


def alternatives(entry):
	"""Other entries with the same variable and sensor (other collections)."""
	return [e for e in variables() if e['index'] == entry['index'] and e['sensor'] == entry['sensor']
	        and e['ref'] != entry['ref']]


def table():
	"""Rows (ref, variable, sensor, collection, resolution, dates, unit, formula) to list the catalog."""
	return [(e['ref'], e['index'], e['sensor'], e['col'], e['m'], e['dr'], e['unit'], e['ft'])
	        for e in variables()]
