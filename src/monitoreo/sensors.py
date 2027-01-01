"""Collections of the sensors of MonitorEO: quality masks, scale and offset of the bands and formula of the variable:

  - the pixel filters ('remove pixels with clouds, water, snow, aerosols') use the QA bands of the catalog
    (*_bandQA): SCL for Sentinel-2 (Cloud Score+ for its clouds), QA_PIXEL and SR_QA_AEROSOL for Landsat and the
    QA bands of each MODIS product;
  - the scale and offset are applied to the bands before the formula (constants of the formulas such as the + 1
    of EVI or the - 0.0018 of the Landsat albedo need reflectances, not raw values);
  - band names of the formulas are matched without case (LST_day_1km is the band LST_Day_1km);
  - flag values of the MODIS products (e.g. 250 = cloud in NDSI_Snow_Cover) are masked;
  - Landsat 7 is only used until 2003-05-31, as the catalog says (failure of its scan line corrector), unless asked
    (quality landsat7: its images with the gaps of the failure, see LANDSAT7; 'fill': only in the steps that the others
    see in part; 'gap': only those of the gap between Landsat 5 and Landsat 8, 2011-11-18 to 2013-03-17);
  - the surface reflectance of Landsat 5 and 7 can be harmonized with that of Landsat 8 and 9 (quality harmonize, see
    HARMONIZE: functions fitted by MonitorEO on Collection 2 with the method of Roy et al. 2016 and the reduced major
    axis of Warton et al. 2006);
  - the snow cover frequency (SCF, formula SCF(green,nir,swir1)) classifies the snow of each image with its own
    rules and masks (SCF below).

References (monitoreo.references gives them, with those of the data, with each result):
    Pasquarella, V. J., Brown, C. F., Czerwinski, W., & Rucklidge, W. J. (2023). Comprehensive quality assessment of
      optical satellite imagery using weakly supervised video learning. In Proceedings of the IEEE/CVF Conference on
      Computer Vision and Pattern Recognition Workshops (CVPRW) (pp. 2125–2135).
      https://doi.org/10.1109/CVPRW59228.2023.00206
    Main-Knorn, M., Pflug, B., Louis, J., Debaecker, V., Müller-Wilm, U., & Gascon, F. (2017). Sen2Cor for
      Sentinel-2. In L. Bruzzone, F. Bovolo, & J. A. Benediktsson (Eds.), Image and Signal Processing for Remote
      Sensing XXIII. SPIE. https://doi.org/10.1117/12.2278218
    Foga, S., Scaramuzza, P. L., Guo, S., Zhu, Z., Dilley, R. D., Beckmann, T., Schmidt, G. L., Dwyer, J. L.,
      Hughes, M. J., & Laue, B. (2017). Cloud detection algorithm comparison and validation for operational Landsat
      data products. Remote Sensing of Environment, 194, 379–390. https://doi.org/10.1016/j.rse.2017.03.026
    Farr, T. G., Rosen, P. A., Caro, E., Crippen, R., Duren, R., Hensley, S., Kobrick, M., Paller, M., Rodriguez,
      E., Roth, L., Seal, D., Shaffer, S., Shimada, J., Umland, J., Werner, M., Oskin, M., Burbank, D., & Alsdorf,
      D. (2007). The Shuttle Radar Topography Mission. Reviews of Geophysics, 45(2), RG2004.
      https://doi.org/10.1029/2005RG000183 (the SRTM of the shadow of the relief of the SCF)
    Roy, D. P., Kovalskyy, V., Zhang, H. K., Vermote, E. F., Yan, L., Kumar, S. S., & Egorov, A. (2016).
      Characterization of Landsat-7 to Landsat-8 reflective wavelength and normalized difference vegetation index
      continuity. Remote Sensing of Environment, 185, 57–70. https://doi.org/10.1016/j.rse.2015.12.024 (the method
      of the pairs of harmonize, and the differences between ETM+ and OLI of quality landsat7)
    Warton, D. I., Wright, I. J., Falster, D. S., & Westoby, M. (2006). Bivariate line-fitting methods for allometry.
      Biological Reviews, 81(2), 259–291. https://doi.org/10.1017/S1464793106007007 (the functions of harmonize)
    Chander, G., Markham, B. L., & Helder, D. L. (2009). Summary of current radiometric calibration coefficients for
      Landsat MSS, TM, ETM+, and EO-1 ALI sensors. Remote Sensing of Environment, 113(5), 893–903.
      https://doi.org/10.1016/j.rse.2009.01.007 (the TOA reflectance of the snow in the shadow of the SCF)
"""

import datetime as dt
import math
import re

import ee

# Bands of Landsat 5 and 7, and of Landsat 8 and 9, with the names used by the formulas of the catalog
LANDSAT_57 = {'SR_B1': 'blue', 'SR_B2': 'green', 'SR_B3': 'red', 'SR_B4': 'nir', 'SR_B5': 'swir1', 'SR_B7': 'swir2',
              'ST_B6': 'st', 'QA_PIXEL': 'QA_PIXEL'}
LANDSAT_89 = {'SR_B2': 'blue', 'SR_B3': 'green', 'SR_B4': 'red', 'SR_B5': 'nir', 'SR_B6': 'swir1', 'SR_B7': 'swir2',
              'ST_B10': 'st', 'QA_PIXEL': 'QA_PIXEL', 'SR_QA_AEROSOL': 'SR_QA_AEROSOL'}
# The bit of QA_RADSAT of each band (1: the detector reached its maximum): Landsat 5 and 7 (the surface temperature of
# Landsat 7 comes from the low gain of its band 6, bit 5, not from the high one, bit 8), and Landsat 8 and 9 (no bit for
# their thermal band)
RADSAT_57 = {'blue': 0, 'green': 1, 'red': 2, 'nir': 3, 'swir1': 4, 'st': 5, 'swir2': 6}
RADSAT_89 = {'blue': 1, 'green': 2, 'red': 3, 'nir': 4, 'swir1': 5, 'swir2': 6}
LANDSAT = [  # collection, bands, last date
	('LANDSAT/LT05/C02/T1_L2', LANDSAT_57, None),
	('LANDSAT/LE07/C02/T1_L2', LANDSAT_57, '2003-06-01'),
	('LANDSAT/LC08/C02/T1_L2', LANDSAT_89, None),
	('LANDSAT/LC09/C02/T1_L2', LANDSAT_89, None),
]
S2 = 'COPERNICUS/S2_SR_HARMONIZED'
CLOUD_SCORE = 'GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED'

# True colour (RGB) of the images of a variable: the red, green and blue surface reflectance bands of each sensor, with
# their scale and offset (reflectance = raw value x scale + offset). Sentinel-2 L2A: B4, B3, B2; Landsat Collection 2
# Level-2: SR_B3, SR_B2, SR_B1 of Landsat 5 and 7 and SR_B4, SR_B3, SR_B2 of Landsat 8 and 9 (named red, green and
# blue by raw_collection); MODIS daily surface reflectance (MOD09GA, MYD09GA, those of the cloud frequency):
# sur_refl_b01, b04, b03. The other MODIS products have no green band (MOD13Q1, MYD13Q1) or no reflectance, and the
# climate data and the fixed layers have no images of the surface: no true colour.
RGB = {
	'Sentinel-2': (['B4', 'B3', 'B2'], 0.0001, 0.0),
	'Landsat': (['red', 'green', 'blue'], 2.75e-05, -0.2),
	'MODIS/061/MOD09GA': (['sur_refl_b01', 'sur_refl_b04', 'sur_refl_b03'], 0.0001, 0.0),
	'MODIS/061/MYD09GA': (['sur_refl_b01', 'sur_refl_b04', 'sur_refl_b03'], 0.0001, 0.0),
}
RGB_BANDS = ['red', 'green', 'blue']  # the bands of the true colour, in this order

# Scene cloud cover property of each sensor, for quality['scene_clouds']
SCENE_CLOUDS = {'Sentinel-2': 'CLOUDY_PIXEL_PERCENTAGE', 'Landsat': 'CLOUD_COVER_LAND'}

# Quality options and their defaults. The pixel filters of MonitorEO (clouds, water, snow, aerosols) remove, in
# every image, the pixels that its QA bands flag; all of them are on by default, but that of water for the variables
# that measure water (see defaults). 'auto' = on, except for the variables that measure what the filter removes (MEASURES).
QUALITY = {
	'clouds': True,        # clouds and cloud shadows
	'water': True,         # water (off for the variables that measure it: see defaults)
	'snow': True,          # snow and ice
	'aerosols': True,      # high aerosol content (Landsat 8 and 9, MODIS NDVI, EVI and LAI)
	'cloud_score': 0.6,    # Sentinel-2 clouds: minimum Cloud Score+ (cs_cdf) of a clear pixel; None = SCL classes
	                       # (in Guajares Cloud Score+ gave an NDVI p5 closer to the reference)
	'scene_clouds': None,  # Sentinel-2 and Landsat: maximum cloud cover of a scene (%), None = all scenes
}
FILTERS = ('clouds', 'water', 'snow', 'aerosols')
# Options of the processing of the images, not kept in the specs when off (so that the records of the files made
# without them do not change): {option: default}. They are off unless asked, but harmonize (True): on for the variables
# that can have it (see no_harmonize) unless given (false: off), as variable.specs does. 'topographic': the topographic
# correction SCS+C of the surface reflectance (see TOPOGRAPHIC). 'snow_ndsi': with the snow filter on, Sentinel-2 and
# Landsat also lose the pixels whose NDSI (green, SWIR1) is that number or more (see snow_ndsi), e.g. 0.4: the snow that
# their QA band misses (patches of snow, its edges), which raises a statistic such as the standard deviation of the
# NDMI. Not for the variables that measure water (open water has a high NDSI too: see snow_ndsi_of).
# 'harmonize': the surface reflectance of Landsat 5 and 7 as that of Landsat 8 and 9 (see HARMONIZE), on by default where
# it applies, so that the series of Landsat that cross 2013 have no step of sensor. 'landsat7': the
# images of Landsat 7 after 2003-05-31 too (true), only those of the steps that the others see in part ('fill'), or only
# those of the gap between Landsat 5 and 8 ('gap'; see LANDSAT7, LANDSAT7_FILL and landsat7_mode). 'view_zenith': the largest view zenith angle (degrees) of the pixels of the daily
# surface reflectance of MODIS (see VIEW_ZENITH), VIEW_ZENITH_DEFAULT where it applies unless given (false: off).
OPTIONS = {'topographic': False, 'snow_ndsi': None, 'harmonize': True, 'landsat7': False, 'view_zenith': None}
# The view zenith angle of the daily surface reflectance of MODIS (MOD09GA, MYD09GA, Collection 6.1): its band
# SensorZenith, in degrees x 100 (1 km). A pixel seen far from the nadir is larger (up to about 2 x 4.8 km at the edge
# of the swath, 55°) and looks through more atmosphere, so the daily NDWI and LSWI keep only those seen at
# VIEW_ZENITH_DEFAULT degrees or less unless asked (quality view_zenith: a number, or false), and so do the RdNBR (its
# NBR before and after the fire) and the cloud frequency (CF: its cloud flags) of MOD09GA. The 8-day MOD09A1 already
# chooses the observation of low view angle of each pixel.
VIEW_ZENITH = {'MODIS/061/MOD09GA': ('SensorZenith', 0.01), 'MODIS/061/MYD09GA': ('SensorZenith', 0.01)}
VIEW_ZENITH_DEFAULT = 40
# the bands of the NDSI of snow_ndsi: (green, SWIR1) with their scale and offset to surface reflectance
SNOW_NDSI = {'Sentinel-2': ('B3', 'B11', 0.0001, 0.0), 'Landsat': ('green', 'swir1', 2.75e-05, -0.2)}
SNOW_NDSI_DEFAULT = 0.4  # the threshold of the check boxes of the QGIS plugin and the Earth Engine app
MEASURES = {  # variables whose signal a filter removes
	'water': {'NDWI', 'Chl-a', 'NDCI', 'WAVI'},  # open water, water quality and aquatic vegetation
	'snow': {'NDSI', 'SCF', 'SCD', 'SMOD'},
	'aerosols': {'ARSL'},
}
# The filter of aerosols also removes the open water of Landsat 8 and 9: SR_QA_AEROSOL gives much of it the level high
# (3). In the lagoon of Fuente de Piedra (Malaga) it flagged up to 96 % of the water pixels of a date (2016-03-03), so
# that only 56 % of the lagoon had data in the spring of 2016 (95 % without it), and its flooded hectares were 149 ha
# off those of Sentinel-2 on average (springs of 2018 to 2026; 18 ha without it). So, for the variables that measure water,
# it is another filter that removes what they measure (see measures). Of 14 water bodies compared with Sentinel-2 (2018,
# 2021 and 2024), without the filter and with dark_water 8 came much closer (Ohrid, Tahoe, Annecy, Mar Menor...), 5 stayed about
# the same and one got worse (Sanabria: dark water, whose NDWI of Landsat is about 0 with the filter or without it).
WATER_AS_AEROSOLS = {'Landsat'}  # the sensors where it happens (Sentinel-2 has no filter of aerosols; MODIS not checked)
S2_SCL = {'clouds': [3, 8, 9, 10], 'water': [6], 'snow': [11]}  # cloud shadow, clouds, cirrus; water; snow
# The water filter 'permanent' (quality {'water': 'permanent'}): instead of the water flagged in each image by its QA
# band, the permanent water of the JRC Global Surface Water (Pekel et al. 2016): the pixels where water was seen in at
# least PERMANENT_WATER['min'] % of the valid observations of 1984-2021 (band occurrence). The flags of each image
# mistake dark surfaces for water: after a fire, QA_PIXEL of Landsat flagged as water 442 ha of the 3,384 ha burned in
# Lanjarón (Sierra Nevada, 2005-11-09) and the SCL of Sentinel-2 can do the same; the burn severity removed them. The
# burn severity (services.burn_severity) uses it whenever the water filter is on; any tool can ask for it.
PERMANENT_WATER = {'image': 'JRC/GSW1_4/GlobalSurfaceWater', 'band': 'occurrence', 'min': 50}

# Snow cover frequency (SCF) of Landsat: the % of the clear observations of each pixel with snow or ice, the mean of
# its images, each 100 (snow) or 0 (no snow). The method of the study of the snow of Sierra Nevada and its glacial
# lakes (OBSNEV), for the whole massif and its north and south slopes, 1985-2026:
#   - in the sun: snow if NDSI >= 0.35, green > 0.1 and NIR > 0.1 (surface reflectance); the green and NIR thresholds
#     discard dark surfaces and water, which can also have a high NDSI. The pixels flagged as water (QA_PIXEL bit 7)
#     are removed (filter 'water');
#   - in the shadow of the relief (ee.Terrain.hillShadow over the SRTM with the sun of each scene): snow in shadow only
#     gets diffuse light and does not reach those thresholds, and the surface reflectance of Landsat 8 and 9 is
#     negative there. Above 1500 m, snow if NDSI >= 0.35 and green >= 0.08 of the TOA reflectance (the water flag is
#     ignored: in shadow it marks shadow, not water); below 1500 m, no data (snow is rare there and the threshold was
#     not checked);
#   - clouds (filter 'clouds'): QA_PIXEL bit 3 (cloud) or bit 9 (medium or high cloud confidence); cloud shadows are
#     kept. Only scenes with CLOUD_COVER below 80 %. The filters of snow and aerosols do not apply.
# The SCF of Sentinel-2 (formula SCF(B3,B8,B11)): the same rules, with the green (B3), NIR (B8) and SWIR1 (B11, 20 m) of
# its L2A surface reflectance in the sun, those of the Level-1C TOA reflectance of the same scene (SCF_TOA) in the shadow
# of the relief (hillShadow with the mean sun of the scene, MEAN_SOLAR_AZIMUTH_ANGLE and MEAN_SOLAR_ZENITH_ANGLE), the
# water of the SCL (S2_SCL) and the clouds of Cloud Score+ (cs_cdf below SCF['cloud_score'], whatever the quality); only
# scenes with CLOUDY_PIXEL_PERCENTAGE below 80 %. Checked in the ZEC Sierra Nevada, seasons 2017-18 to 2025-26, against
# the SCF of Landsat on the days of both (238 days: 99.6 % of the pixels agree in the sun, 95 % in the shadow) and of
# MODIS (Cloud Score+ does not take the snow for clouds more than the ground without snow).
# The SCF of MODIS (Terra MOD10A1, Aqua MYD10A1, formula SCF(NDSI_Snow_Cover)): snow if NDSI_Snow_Cover (100 x the
# NDSI) >= 100 x SCF['ndsi'], the same threshold; clouds, water and the other flags (200-255) of the daily snow product
# have no data (its fixed filters and the valid range of PRODUCTS). It has no rule of the shadow of the relief: the
# NDSI of the product is that of the TOA reflectance, without thresholds of brightness, and its screens (low visible
# reflectance) do not take the snow away in the shadow; checked against the SCF of Landsat 8 and 9 with its rule of the shadow, on the 112 days of both from November to May of 2014-15 to 2024-25 in the high Sierra Nevada, MODIS
# Terra saw 98.4 % of the snow of Landsat in the shadow (pixels of 500 m at least half in the shadow of the sun of the
# scene, 20 minutes after Terra) and 98.4 % in the sun. The snow cover days (SCD) and the snow melt-out day (SMOD) are
# made of the same images (composite.days, composite.melt).
SCF = {
	'ndsi': 0.35,           # minimum NDSI of snow (surface reflectance in the sun, TOA in the shadow)
	'green': 0.1,           # green and NIR surface reflectance of snow in the sun: above these
	'nir': 0.1,
	'toa_green': 0.08,      # green TOA reflectance of snow in the shadow: at least this
	'min_elevation': 1500,  # metres: pixels in the shadow below it have no data
	'shadow_reach': 70,     # reach of the shadows cast by the relief, in pixels (neighborhoodSize of hillShadow)
	'scene_clouds': 80,     # scenes with a CLOUD_COVER (%) below it (Sentinel-2: CLOUDY_PIXEL_PERCENTAGE)
	'cloud_score': 0.6,     # Sentinel-2: a clear pixel has a Cloud Score+ (cs_cdf) of at least this
	'dem': 'USGS/SRTMGL1_003',
}
SCF_TOA = {  # TOA collection of each Landsat collection and of Sentinel-2, with its green and SWIR1 bands
	'LANDSAT/LT05/C02/T1_L2': ('LANDSAT/LT05/C02/T1_TOA', ['B2', 'B5']),
	'LANDSAT/LE07/C02/T1_L2': ('LANDSAT/LE07/C02/T1_TOA', ['B2', 'B5']),
	'LANDSAT/LC08/C02/T1_L2': ('LANDSAT/LC08/C02/T1_TOA', ['B3', 'B6']),
	'LANDSAT/LC09/C02/T1_L2': ('LANDSAT/LC09/C02/T1_TOA', ['B3', 'B6']),
	'COPERNICUS/S2_SR_HARMONIZED': ('COPERNICUS/S2_HARMONIZED', ['B3', 'B11']),
}
SCF_TOA_SCALE = {'COPERNICUS/S2_HARMONIZED': 0.0001}  # TOA reflectance = raw value x it (Landsat TOA: reflectance)
SCF_FILTERS = {'clouds', 'water'}  # fixed: the SCF is the % of the clear observations (see fixed_filters)
CF_CLOUD_SCORE = 0.6  # cloud frequency of Sentinel-2: a pixel is cloud when its Cloud Score+ (cs_cdf) is below it
# The topographic wetness index (TWI, Beven & Kirkby 1979) of MERIT Hydro, formula TWI(elv,upa) of the catalog:
# ln(a / tan β), with a the upstream drainage area per metre of contour, in m (the band upa, in km², times area_scale,
# at least the area of the pixel, divided by the square root of the area of the pixel: Marthews et al. 2015) and tan β
# that of the slope of the band elv (ee.Terrain.slope), at least min_tan_slope (Marthews et al. 2015), computed on the
# grid of the data (see variable._twi, and twiImage of gee/core.js)
TWI = {
	'area_scale': 1e6,       # m² in a km²: the upstream area of MERIT Hydro (upa) is in km²
	'min_tan_slope': 0.001,  # the smallest tan β, so that the flats (slope 0) do not divide by 0
}


def is_scf(entry):
	"""Whether ENTRY is made of the images of the snow cover frequency: the SCF (formula SCF(green,nir,swir1) of
	Landsat, SCF(B3,B8,B11) of Sentinel-2, SCF(NDSI_Snow_Cover) of MODIS), the snow cover days (SCD) and the snow melt-out day
	(SMOD), which have the same formula."""
	return str(entry.get('ft', '')).replace(' ', '').upper().startswith('SCF(')


def is_cf(entry):
	"""Whether ENTRY is the cloud frequency (formula CF(band of the cloud flags))."""
	return str(entry.get('ft', '')).replace(' ', '').upper().startswith('CF(')


def is_twi(entry):
	"""Whether ENTRY is the topographic wetness index (formula TWI(elevation band,upstream area band), see TWI)."""
	return str(entry.get('ft', '')).replace(' ', '').upper().startswith('TWI(')


def rgb_of(entry):
	"""(bands, scale, offset) of the true colour of the images of ENTRY (see RGB), or None if they have none (fixed
	layers, climate, most MODIS products) or the variable compares two periods (RBR: see burn_severity)."""
	if not entry or entry.get('static') or entry.get('two_periods'):
		return None
	return RGB.get(entry.get('sensor')) or RGB.get(entry.get('col'))


def _with_rgb(img, value, entry, resample=None, topo=None):
	"""VALUE (the image 'value' of the variable of the image IMG) with the true colour of IMG: the bands red, green and
	blue (surface reflectance), only on the pixels where VALUE has data, so that they are the same pixels as those of
	the variable (its pixel filters, its own masks and its formula); with TOPO, with the topographic correction (see
	TOPOGRAPHIC) fitted in the study area TOPO, as the variable."""
	bands, scale, offset = rgb_of(entry)
	rgb = ee.Image(img).select(bands).multiply(scale).add(offset)
	if resample:
		rgb = rgb.resample(resample)
	if topo is not None:
		rgb = correct_topography(rgb.updateMask(value.mask()), ee.Image(img), topo)
	return value.addBands(rgb.toFloat().rename(RGB_BANDS).updateMask(value.mask()))


# Topographic correction SCS+C (sun-canopy-sensor + C, Soenen et al. 2005) of the surface reflectance of Landsat
# (quality {'topographic': True}): the slopes facing the sun look brighter, and those facing away darker, than the
# same cover on flat ground. In each image, the illumination of each pixel is
#     IC = cos Z cos S + sin Z sin S cos(A - a)
# (Z, A: the zenith and azimuth of the sun of the scene, 90 - SUN_ELEVATION and SUN_AZIMUTH; S, a: the slope and the
# aspect of the SRTM, ee.Terrain), and each reflectance band L is corrected as
#     L_corrected = L (cos S cos Z + C) / (IC + C),   C = b / m
# with b and m the intercept and the slope of the linear regression of L on IC over the pixels of the scene in the
# study area and its surroundings (its bounding box grown by 'surroundings' metres, at 'scale' metres) with a slope of
# at least 'min_slope' degrees, IC >= 0 and data after the pixel filters: in the mountains of the study area, not over
# the whole scene, where the differences between the covers of the valleys and the plains hide those of the relief.
# Only the pixels with that slope and IC >= 0 are corrected (as Soenen et al. 2005); the others, those of a band whose
# regression has no positive slope (m <= 0: no relation with the illumination) or no pixels, and those outside the
# SRTM (60° N to 56° S) keep their reflectance. The formula of the variable is then computed with the corrected bands;
# the true colour of the same images is corrected too. Checked in Sierra Nevada (Mulhacén and Veleta, slopes over
# 15°), Landsat 8 and 9, July to September 2021: the median NIR of the north and south faces, 0.145 and 0.208, become
# 0.165 and 0.190 (with the regression of the whole scene, 0.167 and 0.190, but the NDVI of the north faces drops from
# 0.131 to 0.074, against 0.121 with that of the study area).
# Not for Sentinel-2: its Level-2A surface reflectance (Sen2Cor) is already corrected for the relief with a DEM, and a
# second correction would overcorrect it. In the same place, the median NIR of the north and south faces of the
# Level-1C (TOA) images of winter 2021-22 is 0.068 and 0.262, and that of the Level-2A images of MonitorEO 0.191 and
# 0.184.
TOPOGRAPHIC = {
	'dem': 'USGS/SRTMGL1_003',  # the DEM of the slope and aspect (that of the SCF too)
	'min_slope': 5,             # degrees: flatter pixels are neither corrected nor used in the regression
	'scale': 90,                # metres of the pixels of the regression of each scene
	'surroundings': 10000,      # metres around the bounding box of the study area of the pixels of the regression
}
# The surface reflectance bands of each sensor (as named by raw_collection) that the correction applies to: not the
# surface temperature of Landsat (st) nor its QA bands
REFLECTANCE = {'Landsat': {'blue', 'green', 'red', 'nir', 'swir1', 'swir2'}}
TOPOGRAPHIC_S2 = 'its Level-2A surface reflectance (Sen2Cor) is already corrected for the relief: use Landsat'

# Harmonization of Landsat 5 and 7 with Landsat 8 and 9 (quality {'harmonize': True}): the OLI of Landsat 8 and 9 has
# narrower bands than the TM of Landsat 5 and the ETM+ of Landsat 7, so the same surface gives other reflectances and
# indices (the NDVI of OLI is higher, also in Collection 2), a step in 2013 in a long series that a trend takes as a
# change. With harmonize, each surface reflectance band of Landsat 5 (TM) and 7 (ETM+) (after its scale and offset)
# becomes
#     OLI = intercept + slope x TM or ETM+
# with the functions that MonitorEO fitted on Collection 2 Level-2 (the folder harmonization/ of its repository: its
# README.md, results.md and coefficients.json): see HARMONIZE_FIT. Landsat 8 and 9 are not changed, nor the surface
# temperature and the QA bands. Until v0.3.103 they were the OLS functions of ETM+ to OLI of Roy et al. (2016, Table 2), fitted
# before Collection 2, also for TM. {sensor: {band: (slope, intercept)}}, the bands as named by raw_collection.
HARMONIZE = {
	'ETM+': {'blue': (0.9663, -0.0032), 'green': (0.9669, 0.001), 'red': (0.9668, -0.0013), 'nir': (1.0225, 0.0048), 'swir1': (0.9883, 0.0018), 'swir2': (0.971, 0.0048)},
	'TM': {'blue': (0.9226, -0.0039), 'green': (0.9028, 0.0), 'red': (0.9707, -0.0052), 'nir': (1.0237, 0.0037), 'swir1': (0.9713, 0.0027), 'swir2': (0.9626, 0.0053)},
}
HARMONIZE_OF = {'LANDSAT/LT05/C02/T1_L2': 'TM', 'LANDSAT/LE07/C02/T1_L2': 'ETM+'}  # {collection: its sensor}
# How they were fitted, for the READMEs and reports (variable.HARMONIZE_TEXT)
HARMONIZE_FIT = ('reduced major axis (RMA) of each band on 6853 pairs of ETM+ and OLI (2013-2016) and 9775 of TM and'
                 ' ETM+ (1999-2011) of the same ground sensed one day apart where the swaths of adjacent paths '
                 'overlap (the method of Roy et al. 2016), at 829 and 891 random points of the 14 biomes of RESOLVE '
                 'weighted by their land area; TM to OLI is TM to ETM+ and then ETM+ to OLI')
# The variables of Landsat that measure water or snow (MEASURES) are not harmonized: the sample of the functions left
# out the pixels of water and snow (their QA flags), so the functions were not checked on the dark reflectance of open
# water, where a small error of a function is a large change of the NDWI, nor on the bright one of snow, where it moves
# the NDSI across its threshold (about 0.4; that of the SCF, SCD and SMOD of Landsat is 0.35, see SCF). {measure: why},
# in the order of no_harmonize.
NO_HARMONIZE_MEASURES = {
	'water': 'the functions of the harmonization were fitted on land without water (its pixels were left out of their '
	         'sample), and on the dark reflectance of open water a small error of a function is a large change of the '
	         'index (an NDWI of open water of 0.33 would become 0.25 or less)',
	'snow': 'the functions of the harmonization were fitted on land without snow (its pixels were left out of their '
	        'sample), and on the bright reflectance of snow a small error moves the NDSI across its threshold of snow '
	        '(about 0.4)',
}
# The aerosols of MODIS (MCD19A2, MAIAC) in Earth Engine: a granule (a tile of a day) that NASA produced again has the
# images of both productions in the collection, so that its values would weigh twice, and those of the old production
# would mix with those of the new one. The system:index of its images is MCD19A2_A<year and day>_<tile>_061_<production>_
# <overpass>, and only that of the newest production of each day and tile is kept (_newest_production). DUPLICATED has the
# months with granules of two productions, first and last: 151,102 of the 2,894,043 granules from
# 2000-02-24 to 2026-12-22, all of them checked on 2026-12-25 (none has three).
# Only the images of these months go through the join that finds them, which is slow over whole years. Never filter by the
# date of production: many granules (in 2022 too) only have the old one.
# Besides, the images of the tiles of both poles (v00 and v17: latitudes over 80°) have the whole globe as their
# footprint, so that filterBounds finds them over any region: they are left out, but over the regions that reach those
# latitudes (POLAR_TILES), or they would be counted among the images of each region.
AEROSOLS_COL = 'MODIS/061/MCD19A2_GRANULES'
ALBEDO_COL = 'MODIS/061/MCD43A3'
DUPLICATED = [('2003-04', '2003-12'), ('2004-02', '2004-02'), ('2008-01', '2008-04'), ('2022-01', '2022-06'),
              ('2023-08', '2023-08')]
POLAR_TILES = {'v00_': (80, 90), 'v17_': (-90, -80)}  # {the tiles, in the system:index: their latitudes}
LANDSAT_SR = (2.75e-05, -0.2)  # scale and offset of the surface reflectance of Landsat Collection 2 Level-2
# The saturated pixels of Landsat (see saturated). A detector of TM and ETM+ (8 bits) that reaches its maximum over a bright
# target gives a value that is not that of the target (Karnieli et al. 2004, https://doi.org/10.1016/j.jag.2004.04.001):
# its bit of QA_RADSAT is 1, and QA_PIXEL does not say it. The pixels with a band of the formula saturated, or with a
# surface reflectance above 1 (MAX_SR, raw: the end of the valid range of USGS), are removed. Not for the variables of
# KEEP_SATURATED, the snow and the albedo: there the saturated pixels are the snow itself. Over 2,000 m in Sierra Nevada,
# December to April of 2004 to 2009, it would lower the mean albedo from 0.66 to 0.31 and the share of snow from 80 to 76 %.
MAX_SR = 43636
KEEP_SATURATED = {'NDSI', 'SCF', 'SCD', 'SMOD', 'ALBEDO'}
# The faulty scenes of Landsat 5. In these periods (the end, excluded) the shutter of its calibration was often out of step
# with the scan mirror, all over the world, and it is in the images: two wide bands of dark stripes from north to south, in
# all the bands (https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies). The thermal band, calibrated with
# it, gives -100 or 80 °C, and QA_PIXEL, whose clouds come from that band too (Zhu & Woodcock 2012,
# https://doi.org/10.1016/j.rse.2011.10.028), has errors: in LT05_202032_20020405 a cloud over all of Monfragüe was clear,
# and the NDVI of that spring was 0.415. USGS flags 2,514 scenes of March to May 2002 (SENSOR_ANOMALIES), but not those of
# before nor that one, so the variables leave out all the scenes of both periods, and the flagged ones of any date.
# The snow and the albedo (KEEP_SATURATED) only leave out the flagged ones and those of FAULTY_SNOW, as they need the dates: in
# Sierra Nevada, the last day of snow of 2002 is 117 like this, 76 without both periods, 108 with everything and 114
# with MODIS. So some of their scenes of both periods still have the stripes.
# MonitorEO found the periods on 2026-12-31 with the surface temperature of up to 20 scenes a day, of rows 22 to 90 and with
# less than 10 % of clouds, against the skin temperature of ERA5-Land. A scene is faulty if the median of the difference is
# over 25 °C, up or down, or its range (p10 to p90) over 40 °C: 0.3 % of those of Landsat 7, 28 % in the first period, 54 % in
# the second, and 1.6 and 0.7 % in the month after each, so good scenes are lost too. Not covered: single days from May
# 2001 to January 2002 (2001-11-19, the worst), about 6 % of the scenes of July and August of 2001 before the first period, 3 % of 1992, and 6 %
# of the spring of 1984, whose clouds QA_PIXEL misses.
FAULTY = {'LANDSAT/LT05/C02/T1_L2': [('2001-08-21', '2001-10-19'), ('2002-01-29', '2002-05-01')]}
FAULTY_SNOW = {'LANDSAT/LT05/C02/T1_L2': [('2002-04-05', '2002-04-06')]}
FAULTY_FLAG = ('SENSOR_ANOMALIES', 'SHUTTER_INTRUSION')
# Landsat 7 after the failure of its scan line corrector (2003-05-31; quality {'landsat7': True}): its images until
# the end of its collection, each with about 22 % of its pixels without data, in stripes that widen towards the edges
# of the scene; they add images to every year from 2003 to 2024 and fill the gap between Landsat 5 (until 2012-05-05)
# and Landsat 8 (from 2013-03-18). Their reflectance is that of ETM+ (harmonize turns it into that of OLI; Roy et al.
# 2016 for the differences between ETM+ and OLI). With quality {'landsat7': 'gap'}, only its images of the gap: from
# 2011-11-18 (when Landsat 5 TM stopped its regular acquisitions; its collection has few images after it) to
# 2013-03-17 (the day before the first image of Landsat 8), first and last days. With them, the results warn of their
# stripes (Landsat7Warning, see coverage.landsat7_warning).
LANDSAT7 = {'collection': 'LANDSAT/LE07/C02/T1_L2', 'slc_failure': '2003-05-31', 'gap': ('2011-11-18', '2013-03-17'),
            'no_data': 0.22}
LANDSAT7_MODES = ('all', 'gap', 'fill')  # the values of quality landsat7 (also true and false), see landsat7_mode
# With quality {'landsat7': 'fill'}, only its images of the steps (years, months...) that Landsat 5, 8 and 9 see on less
# than LANDSAT7_FILL of the region, or that have images on less than that fraction of their days (between Landsat 5 and 8),
# or data on few of the days of a year or a season (coverage.days_in_part): which ones they are needs Earth Engine (variable.filled), and they are then in the quality, under LANDSAT7_STEPS, as
# [[first day, day after the last]]
LANDSAT7_FILL = 0.8
LANDSAT7_STEPS = 'landsat7_steps'
# and for the LST only until this day: Landsat 7 passes 29 minutes earlier than Landsat 8 in 2020 and 129 in 2023, when the
# surface has warmed less (coverage.LANDSAT_HOUR)
LANDSAT7_LST = '2019-12-31'


def snow_ndsi(quality):
	"""The NDSI threshold of QUALITY (snow_ndsi, see OPTIONS): a number greater than 0 and at most 1, or None (not
	asked). ValueError if it is something else."""
	v = (quality or {}).get('snow_ndsi') if isinstance(quality, dict) else None
	if v is None or v is False or (isinstance(v, str) and v.strip().lower() in ('', 'none', 'null', 'false', 'off')):
		return None
	try:
		x = float(v)
	except (TypeError, ValueError):
		raise ValueError(f'quality snow_ndsi: give the NDSI threshold, a number such as 0.4, not {v!r}') from None
	if isinstance(v, bool) or not 0 < x <= 1:
		raise ValueError(f'quality snow_ndsi: the NDSI threshold is greater than 0 and at most 1 (e.g. 0.4), not {v!r}')
	return x


def snow_ndsi_of(entry, quality):
	"""The NDSI threshold that applies to ENTRY with QUALITY (see snow_ndsi), or None: only with its snow filter on
	(not the fixed filters of the SCF, nor 'auto' with the NDSI), for Sentinel-2 and Landsat, and not for the variables
	that measure water (MEASURES['water']: open water has a high NDSI too, so the mask would remove what they measure)."""
	ndsi = snow_ndsi(quality)
	if ndsi is None or entry.get('sensor') not in SNOW_NDSI or entry.get('index') in MEASURES['water']:
		return None
	return ndsi if filters(entry, quality)['snow'] else None


def view_zenith(quality):
	"""The largest view zenith angle of QUALITY (view_zenith, see OPTIONS): a number of degrees greater than 0 and at
	most 90, 'off' (false: no limit), or None (not given). ValueError if it is something else."""
	if not isinstance(quality, dict) or 'view_zenith' not in quality or quality['view_zenith'] is None:
		return None
	v = quality['view_zenith']
	if v is False or (isinstance(v, str) and v.strip().lower() in ('', 'none', 'null', 'false', 'off', 'no')):
		return 'off'
	try:
		x = float(v)
	except (TypeError, ValueError):
		raise ValueError(f'quality view_zenith: give the largest view zenith angle in degrees, a number such as '
		                 f'{VIEW_ZENITH_DEFAULT}, or false, not {v!r}') from None
	if isinstance(v, bool) or not 0 < x <= 90:
		raise ValueError(f'quality view_zenith: the largest view zenith angle is greater than 0 and at most 90 degrees '
		                 f'(e.g. {VIEW_ZENITH_DEFAULT}), or false, not {v!r}')
	return x


def no_view_zenith(entry):
	"""Why the filter of the view zenith angle (see VIEW_ZENITH) cannot be applied to the variable of ENTRY (a text),
	or None if it can: only to the variables of the daily surface reflectance of MODIS of the catalog (MOD09GA,
	MYD09GA: the NDWI, the LSWI, the RdNBR and the cloud frequency)."""
	if entry.get('custom') or entry.get('col') not in VIEW_ZENITH:
		return (f"{entry.get('index')} ({entry.get('sensor')}"
		        f"{', ' + entry['col'] if entry.get('col') else ''}) is not of the daily surface reflectance of MODIS "
		        'of the catalog (MOD09GA, MYD09GA)')
	return None


def view_zenith_of(entry, quality):
	"""The largest view zenith angle (degrees) of the pixels of ENTRY with QUALITY, or None (no limit): the one given,
	VIEW_ZENITH_DEFAULT if not given, for the indices of the daily surface reflectance of MODIS (see no_view_zenith)."""
	if no_view_zenith(entry):
		return None
	v = view_zenith(quality)
	if v == 'off':
		return None
	return float(VIEW_ZENITH_DEFAULT) if v is None else v


def check_view_zenith(entry, quality):
	"""ValueError if QUALITY gives a view zenith angle (a number) for ENTRY, which has no such filter."""
	v = view_zenith(quality)
	if v is not None and v != 'off' and no_view_zenith(entry):
		raise ValueError(f'quality view_zenith (the largest view zenith angle) is for the daily surface reflectance of '
		                 f'MODIS: '
		                 f'{no_view_zenith(entry)}')


def check_snow_ndsi(entry, quality):
	"""ValueError if QUALITY asks for snow_ndsi for ENTRY, whose sensor has no green and SWIR1 bands (only Sentinel-2
	and Landsat have them)."""
	if snow_ndsi(quality) is not None and entry.get('sensor') not in SNOW_NDSI:
		own = 'snow' in PRODUCTS.get(product_of(entry), {})
		raise ValueError(f"quality snow_ndsi (snow by its NDSI) is for Sentinel-2 and Landsat, not for "
		                 f"{entry.get('index')} of {entry.get('sensor')}: "
		                 + ("its own snow filter is quality {\"snow\": true} (on by default)"
		                    if own else "it has no snow filter"))


def _yes(quality, key):
	"""Whether QUALITY asks for the option KEY: true, or a text such as 'true', 'yes', 'on' or '1' (as variable.specs
	reads it); not false, None, 0, 'false', 'no', 'off'."""
	v = (quality or {}).get(key) if isinstance(quality, dict) else None
	if isinstance(v, str):
		return v.strip().lower() in ('true', 'yes', 'on', '1')
	return bool(v)


def harmonize(quality):
	"""Whether QUALITY (that of a spec) asks for the harmonization of Landsat 5 and 7 with Landsat 8 and 9 (see
	HARMONIZE)."""
	return _yes(quality, 'harmonize')


def harmonize_args(quality):
	"""Whether the QUALITY of the arguments of a tool (not that of a spec) harmonizes Landsat 5 and 7 with Landsat 8 and
	9: as harmonize, but on when it does not say (OPTIONS), as variable.specs makes it for the variables that can have
	it (see no_harmonize)."""
	if not isinstance(quality, dict) or 'harmonize' not in quality:
		return OPTIONS['harmonize']
	return harmonize(quality)


def landsat7_mode(quality):
	"""Which images of Landsat 7 after the failure of its scan line corrector QUALITY asks for (see LANDSAT7): 'all'
	(true, 'all', 'yes'...), 'gap' (only those of the gap between Landsat 5 and Landsat 8), 'fill' (only those of the
	steps that the other Landsat see in part: LANDSAT7_FILL), or None (false, missing).
	ValueError for another text."""
	v = (quality or {}).get('landsat7') if isinstance(quality, dict) else None
	if isinstance(v, str):
		t = v.strip().lower()
		if t in LANDSAT7_MODES:
			return t
		if t in ('true', 'yes', 'on', '1'):
			return 'all'
		if t in ('false', 'no', 'off', '0', '', 'none', 'null'):
			return None
		raise ValueError(f'quality landsat7: true (Landsat 7 after 2003-05-31, with the stripes of the failure of its '
		                 f'scan line corrector), "gap" (only from {LANDSAT7["gap"][0]} to {LANDSAT7["gap"][1]}, between '
		                 f'Landsat 5 and Landsat 8), "fill" (only in the steps that Landsat 5, 8 and 9 see on less than '
		                 f'{LANDSAT7_FILL:.0%} of the region) or false, not {v!r}')
	return 'all' if v else None


def landsat7(quality):
	"""Whether QUALITY asks for images of Landsat 7 after the failure of its scan line corrector, all of them or those
	of the gap between Landsat 5 and Landsat 8 (see landsat7_mode)."""
	return landsat7_mode(quality) is not None


def no_harmonize(entry):
	"""Why the harmonization of Landsat 5 and 7 (see HARMONIZE) cannot be applied to the variable of ENTRY (a text), or
	None if it can: only to the variables computed from the surface reflectance of Landsat, not to its surface
	temperature, the cloud frequency nor the variables that measure water or snow (NO_HARMONIZE_MEASURES: the NDWI, the
	NDSI and the snow cover frequency, days and melt-out day, whose thresholds of NDSI and reflectance are those of each
	sensor as it is)."""
	if entry.get('sensor') != 'Landsat':
		return f"{entry.get('index')} ({entry.get('sensor')}) is not a variable of Landsat"
	for measure, text in NO_HARMONIZE_MEASURES.items():  # first: the SCF, SCD and SMOD are snow by its NDSI too
		if entry.get('index') in MEASURES[measure]:
			return f"{entry.get('index')} ({entry.get('sensor')}) measures {measure}: {text}"
	return no_topographic(entry)


def check_harmonize(entry, quality):
	"""ValueError, before Earth Engine, if QUALITY asks for the harmonization of a variable that cannot have it (see
	no_harmonize)."""
	if harmonize(quality):
		why = no_harmonize(entry)
		if why:
			raise ValueError(f'the harmonization of Landsat 5 and 7 with Landsat 8 and 9 (quality harmonize) is for the '
			                 f'surface reflectance of Landsat: {why}. Leave it off')


def check_landsat7(entry, quality):
	"""ValueError if QUALITY asks for the images of Landsat 7 after 2003-05-31 (see LANDSAT7) for a variable that is
	not of Landsat."""
	if landsat7(quality) and entry.get('sensor') != 'Landsat':
		raise ValueError(f"quality landsat7 (Landsat 7 after the failure of its scan line corrector) is for the variables "
		                 f"of Landsat, not for {entry.get('index')} of {entry.get('sensor')}")


def _next_day(day):
	return (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()


def landsat_parts(quality=None):
	"""The Landsat collections that MonitorEO reads with QUALITY, as filterDate takes their dates: [(collection, bands,
	first date or None, date after the last or None)], as LANDSAT; Landsat 7 without its last date with quality
	landsat7 true, and also from the first to the last day of the gap with landsat7 'gap' (two parts of Landsat 7), or in
	the steps of LANDSAT7_STEPS with 'fill' (a part each; without them, not known yet, none)."""
	mode = landsat7_mode(quality)
	out = []
	for c, b, last in LANDSAT:
		if c == LANDSAT7['collection'] and mode == 'all':
			out.append((c, b, None, None))
		else:
			out.append((c, b, None, last))
		if c == LANDSAT7['collection'] and mode == 'gap':
			out.append((c, b, LANDSAT7['gap'][0], _next_day(LANDSAT7['gap'][1])))
		if c == LANDSAT7['collection'] and mode == 'fill':
			out += [(c, b, a, z) for a, z in filled_spans(quality.get(LANDSAT7_STEPS), last)]
	return out


def filled_spans(steps, since):
	"""STEPS ([[first day, day after the last]]) from SINCE on, in order and with those that touch each other joined."""
	out = []
	for a, z in sorted((max(str(a), since), str(z)) for a, z in steps or [] if str(z) > since):
		if out and a <= out[-1][1]:
			out[-1][1] = max(out[-1][1], z)
		else:
			out.append([a, z])
	return [tuple(x) for x in out]


def _harmonized(col, sensor):
	"""The images of the Landsat 5 or 7 collection COL (bands named as in LANDSAT_57) of SENSOR ('TM' or 'ETM+', see
	HARMONIZE_OF) with their surface reflectance bands harmonized with Landsat 8 and 9 (HARMONIZE), still as raw values of
	the scale and offset of LANDSAT_SR (so that the formulas, the true colour and the masks read them as those of the
	other collections)."""
	scale, offset = LANDSAT_SR
	table = HARMONIZE[sensor]
	bands = list(table)
	slope = ee.Image.constant([table[b][0] for b in bands])
	# raw' = (intercept + slope x (raw x scale + offset) - offset) / scale = raw x slope + (intercept + (slope - 1) offset) / scale
	add = ee.Image.constant([(table[b][1] + (table[b][0] - 1) * offset) / scale for b in bands])

	def one(i):
		i = ee.Image(i)
		return i.addBands(i.select(bands).multiply(slope).add(add).toFloat().rename(bands), None, True)

	return col.map(one)


def topographic(quality):
	"""Whether QUALITY asks for the topographic correction (see TOPOGRAPHIC): true, or a text such as 'true', 'yes',
	'on' or '1' (as variable.specs reads it); not false, None, 0, 'false', 'no', 'off'."""
	return _yes(quality, 'topographic')


def no_topographic(entry):
	"""Why the topographic correction cannot be applied to the variable of ENTRY (a text), or None if it can: only to
	the variables of the surface reflectance of Landsat. Sentinel-2 is already corrected (see TOPOGRAPHIC), the snow
	cover frequency and days have their own rules in the shadow of the relief (see SCF), the cloud frequency reads no
	reflectance, the land surface temperature is not a reflectance, and the other sensors and the fixed layers have no
	reflectance bands of their own scenes."""
	name = f"{entry.get('index')} ({entry.get('sensor')})"
	if entry.get('sensor') == 'Sentinel-2':
		return f'{name}: {TOPOGRAPHIC_S2}'
	if entry.get('sensor') not in REFLECTANCE or entry.get('static'):
		return f'{name} is not a surface reflectance of Landsat'
	if is_scf(entry):
		return f'{name} has its own rules for the snow in the shadow of the relief'
	if is_cf(entry):
		return f'{name} counts clouds, not reflectances'
	ft = str(entry.get('ft', '')).strip()
	ft = ft[2:-1] if ft.startswith('N(') and ft.endswith(')') else ft  # the bands of a normalized difference
	used = {t.lower() for t in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', ft)}  # without Earth Engine (see parse_formula)
	if not used or not used <= {b.lower() for b in REFLECTANCE[entry['sensor']]}:
		return f'{name} is not computed from surface reflectances'
	return None


def check_topographic(entry, quality):
	"""ValueError, before Earth Engine, if QUALITY asks for the topographic correction of a variable that cannot have it
	(see no_topographic)."""
	if not topographic(quality):
		return
	why = no_topographic(entry)
	if why:
		raise ValueError(f'the topographic correction (quality topographic) is for the surface reflectance of Landsat: '
		                 f'{why}. Leave it off')


def _sun(img):
	"""(zenith, azimuth) of the sun of the Landsat scene IMG, in degrees (ee.Number)."""
	return ee.Number(90).subtract(ee.Number(img.get('SUN_ELEVATION'))), ee.Number(img.get('SUN_AZIMUTH'))


def correct_topography(data, img, region):
	"""The reflectance bands DATA (reflectance, after scale, offset and pixel filters) of the Landsat scene IMG with
	the topographic correction SCS+C (see TOPOGRAPHIC), fitted in REGION (the study area) and its surroundings: the same
	bands, corrected where it applies."""
	bands = data.bandNames()
	deg = math.pi / 180
	zenith, azimuth = _sun(img)
	zenith, azimuth = zenith.multiply(deg), azimuth.multiply(deg)
	dem = ee.Image(TOPOGRAPHIC['dem'])
	slope_deg = ee.Terrain.slope(dem)
	slope = slope_deg.multiply(deg)
	aspect = ee.Terrain.aspect(dem).multiply(deg)
	flat = slope.cos().multiply(zenith.cos())  # cos S cos Z
	ic = flat.add(slope.sin().multiply(zenith.sin()).multiply(aspect.multiply(-1).add(azimuth).cos())).rename('ic')
	valid = data.mask().reduce(ee.Reducer.min())
	use = slope_deg.gte(TOPOGRAPHIC['min_slope']).And(ic.gte(0)).And(valid)
	n = bands.size()
	times = bands.map(lambda b: ee.String(b).cat('_ic'))
	stack = ee.Image.cat([ic, ic.multiply(ic).rename('ic2'), data, data.multiply(ic).rename(times)]).updateMask(use)
	area = (region.geometry() if isinstance(region, ee.FeatureCollection) else ee.Geometry(region)).bounds(1000) \
		.buffer(TOPOGRAPHIC['surroundings'], 1000)
	means = stack.reduceRegion(ee.Reducer.mean(), area, TOPOGRAPHIC['scale'], maxPixels=1e9, bestEffort=True,
	                           tileScale=4)

	def coefficients():  # C of each band, and 1 where its regression has a positive slope
		mic = ee.Number(means.get('ic'))
		variance = ee.Number(means.get('ic2')).subtract(mic.multiply(mic))

		def of(b):
			mb = ee.Number(means.get(b))
			cov = ee.Number(means.get(ee.String(b).cat('_ic'))).subtract(mic.multiply(mb))
			m = ee.Number(ee.Algorithms.If(variance.gt(1e-12), cov.divide(variance), 0))
			ok = m.gt(0)
			c = ee.Number(ee.Algorithms.If(ok, mb.subtract(m.multiply(mic)).divide(m), 0))
			return ee.List([c, ok])

		return bands.map(of)

	none = ee.List.repeat(ee.List([0, 0]), n)
	coef = ee.List(ee.Algorithms.If(ee.Algorithms.IsEqual(means.get('ic'), None), none, coefficients()))
	c = ee.Image.constant(coef.map(lambda x: ee.List(x).get(0))).rename(bands)
	ok = ee.Image.constant(coef.map(lambda x: ee.List(x).get(1))).rename(bands)
	corrected = data.multiply(c.add(flat)).divide(c.add(ic))
	where = use.And(ok).And(c.add(ic).gt(0)).unmask(0)
	return data.where(where, corrected)


def _no_rgb(entry):
	return ValueError(f"{entry['index']} ({entry['sensor']}) has no true colour: only the variables of Sentinel-2 and "
	                  'Landsat and the cloud frequency of MODIS (MOD09GA, MYD09GA) have images with red, green and '
	                  'blue bands')


def fixed_filters(entry):
	"""Pixel filters always on for ENTRY, whatever the quality, or None if they can be chosen: those of the snow cover
	frequency, clouds and water (never snow, what it measures, nor aerosols); none for the fixed layers without dates
	(elevation, slope, topographic wetness index, WorldClim) and for the cloud frequency (clouds are what it
	measures)."""
	if entry.get('static') or is_cf(entry):
		return []
	return [f for f in FILTERS if f in SCF_FILTERS] if is_scf(entry) else None


def bits(band, first, last=None):
	"""Value of the bits FIRST to LAST of a QA band."""
	last = first if last is None else last
	return band.rightShift(first).bitwiseAnd((1 << (last - first + 1)) - 1)


def _modis_cloud_state(qa):
	# bits 3-4: 0 clear, 1 cloudy, 2 mixed, 3 not set (assumed clear)
	state = bits(qa, 3, 4)
	return state.eq(0).Or(state.eq(3))


def _modis_09_clouds(qa):
	# MOD09GA, MYD09GA state_1km: bits 0-1 clear (0) or assumed clear (3), no cloud shadow (bit 2) and no cloud of the
	# internal algorithm (bit 10)
	state = bits(qa, 0, 1)
	return state.eq(0).Or(state.eq(3)).And(bits(qa, 2).eq(0)).And(bits(qa, 10).eq(0))


def _vi_clouds(i):
	# MOD13Q1: SummaryQA 3 = cloudy; DetailedQA bit 8 adjacent cloud, 10 mixed clouds, 15 shadow
	qa = i.select('DetailedQA')
	return i.select('SummaryQA').neq(3).And(bits(qa, 8).eq(0)).And(bits(qa, 10).eq(0)).And(bits(qa, 15).eq(0))


# collections with a gap-filled version, made once a year: {collection: its gap-filled version}. The images are those of
# the gap-filled version up to its last one in the catalog (catalog.json, collections: the date the references cite
# too, so that a new year of it changes neither the values nor their citation until the catalog is updated; see
# tests/test_ee.py), and those of the collection after it (the evapotranspiration of MODIS: MOD16A2.061 begins in
# 2021, MOD16A2GF.061 covers 2000 to the end of last year, with the same bands). They have no filter of clouds
# (2026-12-28): the values under clouds are filled already, and without them the totals were too low (the ET of 2019 of
# Picos de Europa, 467 mm instead of 611) and the annual means too high (by 10 % there, from 2001 to 2025), because the
# clouds are more frequent when the ET is low. Nor the images not filled yet, so that the last year is computed as the
# others: from 2022 to 2025, the annual mean of MOD16A2.061 without the filter was 0 to 5 % away from that of
# MOD16A2GF.061 in Picos de Europa and Sierra Bermeja, and with it -2 to 11 % (see coverage.not_filled_warning)
GAP_FILLED = {'MODIS/061/MOD16A2': 'MODIS/061/MOD16A2GF'}

SHARED_UNIT = re.compile(r'/(?:(\d+) days|day)\]$')


def image_days(entry):
	"""(the days of each image, whether its value is their total) of a variable whose images each cover several days and
	whose sum is a total of days: (8, True) the ET of MODIS (kg/m²/8 days), (8, False) its LE (J/m²/day, a mean rate);
	None for the others. The last image of each year has fewer days, until 31 December (5, or 6 in a leap year)."""
	from . import coverage
	unit = SHARED_UNIT.search(str((entry or {}).get('unit') or ''))
	if not unit or entry.get('static') or not re.match(r'\d+\s*-?\s*days?$', str(entry.get('tr') or '').strip().lower()):
		return None
	days = coverage.step_days(entry)
	return (days, bool(unit.group(1))) if days > 1 else None


# The land/water flag of the products of MODIS is a coarse map of the water, with shorelines much wider than the shore, and not
# what each image sees: in spring 2023 it gave as land, class 1, 46 % of Monfragüe and 34 % of El Teide, a volcano without
# lakes with 41 % of «shorelines» and 25 % of «shallow inland water» (dark lava), and the islands of Cíes and Ons as ocean. So
# the class only says how much water a pixel needs to be removed, as seen by Landsat (the occurrence of the JRC Global Surface
# Water, PERMANENT_WATER, mean of the pixel): {class: the occurrence (%) from which it is water}. The classes not named (deep
# water) are always removed. In 14 protected areas of Spain, against the ESA WorldCover (10 m), it keeps over 99 % of the pixels of
# land (66 % with the class land alone) and 21 % of those with half or more of water, the ones of the shore that the JRC does not see so often
WATER_SEEN = PERMANENT_WATER['min']  # land and shorelines: half or more of the observations, as the filter permanent
WATER_DOUBTFUL = 10  # shallow or ephemeral water: from 1 to 25 % the results are almost the same (our choice)
LAND_WATER = {0: WATER_DOUBTFUL, 1: WATER_SEEN, 2: WATER_SEEN, 3: WATER_DOUBTFUL, 4: WATER_DOUBTFUL}  # shallow ocean, land,
# shorelines, shallow inland water, ephemeral water; not 5 deep inland water, 6 moderate or continental ocean, 7 deep ocean
LAND_WATER_LAI = {0: WATER_SEEN, 1: WATER_SEEN, 2: WATER_DOUBTFUL}  # land, shore, fresh water; not 3 ocean


def _modis_land(flag, limits=LAND_WATER):
	"""Mask of the pixels that are not water by the land/water class FLAG of a product of MODIS and the water seen by Landsat:
	those whose occurrence of water is under the one of their class in LIMITS (LAND_WATER)."""
	return water_occurrence(True).lt(flag.remap(list(limits), list(limits.values()), 0))


def _surface_reflectance(band):
	"""The pixel filters of the surface reflectance of MODIS from its state flags BAND (state_1km of the daily MOD09GA
	and MYD09GA, StateQA of the 8-day MOD09A1 and MYD09A1, with the same bits): bits 0-1 cloud state (0 clear, 3 assumed
	clear), 2 cloud shadow, 3-5 land/water (see LAND_WATER), 6-7 aerosols (3 high), 10 internal cloud flag, 15 internal snow
	mask."""
	return {
		'clouds': lambda i: _modis_09_clouds(i.select(band)),
		'water': lambda i: _modis_land(bits(i.select(band), 3, 5)),
		'snow': lambda i: bits(i.select(band), 15).eq(0),
		'aerosols': lambda i: bits(i.select(band), 6, 7).neq(3),
	}


def _modis_snow_of_day(snow_col, qa):
	"""Snow filter of a MODIS product without a snow flag (the LST of MOD11A1 and MYD11A1) from the daily snow product
	of the same satellite SNOW_COL (MOD10A1 or MYD10A1, 500 m): keeps the pixels of the product (those of its band QA,
	1 km) without snow that day, where none of its pixels of 500 m has an NDSI_Snow_Cover of 35 or more (that of the SCF
	of MODIS, see catalog.SCF_MODIS_F); a day without a snow image, or its flags (200-255: clouds, night...), no snow."""
	def keep(i):
		day = ee.Date(i.get('system:time_start'))
		none = ee.Image.constant(0).rename('NDSI_Snow_Cover').toUint8()  # a day without a snow image: no snow
		v = (ee.ImageCollection(snow_col).filterDate(day, day.advance(1, 'day')).select('NDSI_Snow_Cover')
		     .merge(ee.ImageCollection([none])).max()
		     .setDefaultProjection(ee.Projection('SR-ORG:6974').atScale(463.312716527917)))  # the grid of MOD10A1
		snow = v.gte(35).And(v.lte(100)).unmask(0)
		# any snow in the pixel of the LST (not only in the snow pixel of its centre)
		snow = snow.reduceResolution(ee.Reducer.max(), maxPixels=64).reproject(i.select(qa).projection())
		return snow.Not()
	return keep


def _modis_lst_quality(qa):
	"""Quality filter of the LST of MOD11A1 and MYD11A1 from their band QA (QC_Day, QC_Night): keeps the pixels of good
	quality (bits 0-1 = 0) and those of other quality (1) whose stated mean error of the LST is 1 K or less (bits 6-7 =
	0). These have a more uncertain emissivity (bits 4-5), as most dry and bare land: without them Tabernas has
	data on 7 % of its area in summer. Against Landsat (same pixel and day) and air temperature stations they are as good
	as the first ones; those of an error up to 2 K are colder in the mountains and more often have clouds: left out."""
	def keep(i):
		q = i.select(qa)
		return bits(q, 0, 1).eq(0).Or(bits(q, 0, 1).eq(1).And(bits(q, 6, 7).eq(0)))
	return keep


# MODIS (and other) products: the valid raw values of their bands (flags outside them) and the mask of each pixel
# filter {collection: {'valid': (band, max raw value[, min raw value]) or a list of them, filter: f(img) -> 1 = keep}}
PRODUCTS = {
	'MODIS/061/MOD13Q1': {  # DetailedQA: bits 6-7 aerosols (3 high), 11-13 land/water (see LAND_WATER), 14 snow/ice
		'clouds': _vi_clouds,
		'water': lambda i: _modis_land(bits(i.select('DetailedQA'), 11, 13)),
		'snow': lambda i: i.select('SummaryQA').neq(2).And(bits(i.select('DetailedQA'), 14).eq(0)),
		'aerosols': lambda i: bits(i.select('DetailedQA'), 6, 7).neq(3),
	},
	# LST of an error of 1 K or less (_modis_lst_quality); snow: that of the daily snow product of the same satellite and day (MOD11A1 has no flag)
	'MODIS/061/MOD11A1': {'clouds': _modis_lst_quality('QC_Day'),
	                      'snow': _modis_snow_of_day('MODIS/061/MOD10A1', 'QC_Day')},
	# the night LST of the same images (LST_NIGHT: the entry names this product, its field product), its own QC_Night
	'MODIS/061/MOD11A1#night': {'clouds': _modis_lst_quality('QC_Night'),
	                            'snow': _modis_snow_of_day('MODIS/061/MOD10A1', 'QC_Night')},
	# ECOSTRESS LST of 70 m (Hook & Hulley 2022): its bands cloud (1 cloud) and water (1 water); LST out of 150-400 K
	# (no surface of the Earth has it) has no value
	'NASA/ECOSTRESS/L2T_LSTE/V2': {'valid': ('LST', 400, 150), 'clouds': lambda i: i.select('cloud').eq(0),
	                               'water': lambda i: i.select('water').eq(0)},
	'MODIS/061/MOD16A2': {'valid': ('ET', 32700)},  # no filter of clouds: see GAP_FILLED
	'MODIS/061/MCD15A3H': {  # FparExtra_QC: bits 0-1 land/sea (see LAND_WATER_LAI), 2 snow, 3 aerosol, 4 cirrus, 5 cloud, 6 shadow
		'valid': ('Lai', 100),
		'clouds': lambda i: _modis_cloud_state(i.select('FparLai_QC')).And(bits(i.select('FparExtra_QC'), 4, 6).eq(0)),
		'water': lambda i: _modis_land(bits(i.select('FparExtra_QC'), 0, 1), LAND_WATER_LAI),
		'snow': lambda i: bits(i.select('FparExtra_QC'), 2).eq(0),
		'aerosols': lambda i: bits(i.select('FparExtra_QC'), 3).eq(0),
	},
	# NDSI_Snow_Cover 200-255 are flags (the classes of NDSI_Snow_Cover_Class: 237 inland water, 239 ocean,
	# 250 cloud, ...), not values: masked always
	'MODIS/061/MOD10A1': {
		'valid': ('NDSI_Snow_Cover', 100),
		'clouds': lambda i: i.select('NDSI_Snow_Cover_Class').unmask(0).neq(250),
		'water': lambda i: i.select('NDSI_Snow_Cover_Class').unmask(0).remap([237, 239], [0, 0], 1),
	},
	'MODIS/061/MCD19A2_GRANULES': {  # AOD_QA: bits 0-2 cloud mask (1 clear), 3-4 land (0), water (1), snow, ice
		'clouds': lambda i: bits(i.select('AOD_QA'), 0, 2).eq(1),
		'water': lambda i: bits(i.select('AOD_QA'), 3, 4).neq(1),
		'snow': lambda i: bits(i.select('AOD_QA'), 3, 4).lt(2),
	},
	# 0 = full BRDF inversion, 1 = magnitude inversion (too few clear observations, as over snow and in cloudy
	# winters: only 0 left almost no albedo of snow); both are retrievals, 255 (fill) is not
	'MODIS/061/MCD43A3': {'clouds': lambda i: i.select('BRDF_Albedo_Band_Mandatory_Quality_shortwave').lte(1)},
	# daily surface reflectance (the RdNBR of MODIS), its band state_1km (see _surface_reflectance)
	'MODIS/061/MOD09GA': _surface_reflectance('state_1km'),
	# surface reflectance of 8 days (the NDWI and the LSWI of MODIS), its band StateQA, with the same bits
	'MODIS/061/MOD09A1': _surface_reflectance('StateQA'),
	# yearly GPP and NPP: their fill values (water, built-up, barren, snow and ice, not classified) above the valid
	# range of each band, Gpp 0-65500 (65529-65535) and Npp -30000-32700 (32761-32767); no pixel filters
	'MODIS/061/MOD17A3HGF': {'valid': [('Gpp', 65500), ('Npp', 32700)]},
	# monthly burned area (the burn date): BurnDate 1-366; 0 (unburned) and the negative flags have no data
	'MODIS/061/MCD64A1': {'valid': ('BurnDate', 366, 1)},
	'ESA/CCI/FireCCI/5_1': {'valid': ('BurnDate', 366, 1)},
}
PRODUCTS['MODIS/061/MYD13Q1'] = PRODUCTS['MODIS/061/MOD13Q1']
PRODUCTS['MODIS/061/MYD11A1'] = dict(PRODUCTS['MODIS/061/MOD11A1'],
                                     snow=_modis_snow_of_day('MODIS/061/MYD10A1', 'QC_Day'))
PRODUCTS['MODIS/061/MYD11A1#night'] = dict(PRODUCTS['MODIS/061/MOD11A1#night'],
                                           snow=_modis_snow_of_day('MODIS/061/MYD10A1', 'QC_Night'))
# the daily snow product of the snow filter of the LST of MODIS (see _modis_snow_of_day), to cite it
SNOW_OF_DAY = {'MODIS/061/MOD11A1': 'MODIS/061/MOD10A1', 'MODIS/061/MOD11A1#night': 'MODIS/061/MOD10A1',
               'MODIS/061/MYD11A1': 'MODIS/061/MYD10A1', 'MODIS/061/MYD11A1#night': 'MODIS/061/MYD10A1'}
PRODUCTS['MODIS/061/MYD10A1'] = PRODUCTS['MODIS/061/MOD10A1']
PRODUCTS['MODIS/061/MYD09GA'] = PRODUCTS['MODIS/061/MOD09GA']
PRODUCTS['MODIS/061/MYD09A1'] = PRODUCTS['MODIS/061/MOD09A1']
PRODUCTS['MODIS/061/MYD17A3HGF'] = PRODUCTS['MODIS/061/MOD17A3HGF']


def product_of(entry):
	"""The key of PRODUCTS of ENTRY: its field product (the night LST of MODIS, whose images are those of the day LST
	with another QA band), or its collection."""
	return entry.get('product') or entry['col']


def solar_hours(col, hours):
	"""The images of COL taken between the local solar hours HOURS (first, last; across midnight when first > last,
	e.g. [22, 4]): the hour of each image, that of its time (UTC) plus the longitude of the centre of its footprint / 15
	(the ISS, of ECOSTRESS, passes at every hour of the day)."""
	first, last = float(hours[0]), float(hours[1])

	def hour(img):
		lon = ee.Number(img.geometry().centroid(1000).coordinates().get(0))
		h = ee.Number(ee.Date(img.get('system:time_start')).getFraction('day')).multiply(24).add(lon.divide(15))
		return img.set('solar_hour', h.add(48).mod(24))
	col = col.map(hour)
	if first > last:
		return col.filter(ee.Filter.Or(ee.Filter.gte('solar_hour', first), ee.Filter.lt('solar_hour', last)))
	return col.filter(ee.Filter.And(ee.Filter.gte('solar_hour', first), ee.Filter.lt('solar_hour', last)))


def valid_ranges(product):
	"""[(band, max raw value, min raw value or None)] of the 'valid' of PRODUCT (see PRODUCTS): its bands without flags."""
	valid = product.get('valid')
	if not valid:
		return []
	return [(v[0], v[1], v[2] if len(v) > 2 else None) for v in ([valid] if isinstance(valid[0], str) else valid)]


WATER_MODES = ('qa', 'permanent', 'off')  # the three states of the water filter (water_mode)
OFF = ('off', 'false', 'no', '0', '')  # the words of a filter turned off (quality {'water': 'off'})


def is_off(value):
	"""Whether VALUE, that of a pixel filter in a quality, turns it off: False, None, 0 or one of OFF."""
	return value is False or value is None or value == 0 or str(value).lower() in OFF


def water_mode(quality, burn=False):
	"""The state of the water filter of QUALITY: 'qa' (the water flagged by the QA band of each image), 'permanent'
	(the permanent water of the JRC Global Surface Water, PERMANENT_WATER) or 'off'. Its default (True, 'auto' or not
	given): 'qa', or 'permanent' with BURN (the burn severity, fire.burn_quality)."""
	w = (quality or {}).get('water', QUALITY['water'])
	if is_off(w):
		return 'off'
	w = str(w).lower()
	if w in ('qa', 'permanent'):
		return w
	return 'permanent' if burn else 'qa'


def water_quality(mode):
	"""The quality {'water': ...} of the state MODE of the water filter (WATER_MODES; e.g. --water of the command
	line): 'qa', 'permanent' or False."""
	mode = str(mode).lower()
	if mode not in WATER_MODES:
		raise ValueError(f"unknown water filter {mode}: use {', '.join(WATER_MODES)}")
	return {'water': False if mode == 'off' else mode}


def water_permanent(quality):
	"""Whether QUALITY asks for the permanent water of the JRC Global Surface Water instead of the water flagged by
	the QA bands ({'water': 'permanent'})."""
	return str((quality or {}).get('water')).lower() == 'permanent'


def permanent_water_of(entry, quality):
	"""Whether the images of ENTRY lose the permanent water (water_permanent) with QUALITY: with the water filter on,
	and not for the variables with fixed filters (the SCF and the CF keep their own water, whatever QUALITY says)."""
	return fixed_filters(entry) is None and filters(entry, quality)['water'] and water_permanent(quality)


# the products of MODIS whose water filter combines their flag of land and water with the water seen by Landsat (LAND_WATER)
WATER_FLAGGED = tuple(f'MODIS/061/{p}' for p in ('MOD13Q1', 'MYD13Q1', 'MOD09A1', 'MYD09A1', 'MOD09GA', 'MYD09GA', 'MCD15A3H'))


def flagged_water_of(entry, quality):
	"""Whether the water filter of ENTRY with QUALITY is that of a product of MODIS (WATER_FLAGGED), by its class of land and water
	and the water of the JRC, and not the permanent water alone (permanent_water_of)."""
	return product_of(entry) in WATER_FLAGGED and filters(entry, quality)['water'] and not water_permanent(quality)


# the ocean of the water body mask of the Copernicus DEM (no tile: open ocean)
OCEAN = {'image': 'COPERNICUS/DEM/GLO30_2024_1', 'band': 'WBM', 'value': 1}
COARSE = 100  # m: from this pixel on, the water of the JRC (30 m) is its mean over the pixel (water_occurrence)


def water_occurrence(coarse=False):
	"""Image of the occurrence of water of the JRC Global Surface Water (PERMANENT_WATER): the % of its observations with water, 0
	where it was never seen. COARSE, for the pixels of MODIS: its mean over all the pixel, with the ocean of OCEAN as 100, since the
	JRC gives 0 to the shallow sea far from the coast. The reduced versions of the image that Earth Engine keeps leave out the land
	without water, so a pixel with a narrow river had the occurrence of the river. updateMask(1): some pixels of the JRC have a mask of
	1/255, their weight in the mean. The mean is over the pixel of the result: on a map drawn finer than the data, over a smaller one."""
	w = PERMANENT_WATER
	img = ee.Image(w['image']).select(w['band']).unmask(0)
	if not coarse:
		return img
	ocean = ee.ImageCollection(OCEAN['image']).select(OCEAN['band']).mosaic().unmask(OCEAN['value']).eq(OCEAN['value'])
	# 128: all the pixels of 30 m of one of 250 m; bigger ones, from a reduced version (up to 1.7 points of a region at 500 m),
	# as with more the maps of a country take 10 times longer
	img = img.updateMask(ee.Image(1)).reduceResolution(ee.Reducer.mean(), bestEffort=True, maxPixels=128)
	return img.where(ocean, 100)  # after the mean: before it, the DEM is read at 30 m, 15 times slower


def permanent_land(coarse=False):
	"""Mask of the pixels that are not permanent water (PERMANENT_WATER): 1 where water was seen in less than its
	'min' % of the observations of the JRC Global Surface Water, or never observed as water (COARSE: see water_occurrence)."""
	return water_occurrence(coarse).lt(PERMANENT_WATER['min'])


def defaults(entry):
	"""The quality options (QUALITY) of ENTRY when none is given: the filter of water is off for the variables that measure
	water (MEASURES: NDWI, Chl-a, NDCI, WAVI), whose values it would remove, as in the QGIS plugin and the Earth Engine
	app; given as true (or qa, or permanent), it is on, with a warning (coverage.filters_warning)."""
	return dict(QUALITY, water=False) if measures('water', entry or {}) else dict(QUALITY)


def filters(entry, quality=None):
	"""Pixel filters (clouds, water, snow, aerosols) that apply to ENTRY with QUALITY: {filter: True/False}, with
	'auto' resolved and False for the filters its sensor has no QA band for (e.g. aerosols of Sentinel-2); with fixed
	filters (the SCF), those, whatever QUALITY says."""
	fixed = fixed_filters(entry)
	if fixed is not None:
		return {f: f in fixed for f in FILTERS}
	quality = dict(defaults(entry), **(quality or {}))
	sensor, col = entry['sensor'], entry['col']
	available = {'Sentinel-2': {'clouds', 'water', 'snow'}, 'Landsat': set(FILTERS)}.get(sensor)
	if available is None:
		available = {f for f in FILTERS if f in PRODUCTS.get(product_of(entry), {})}
	out = {}
	for f in FILTERS:
		on = quality[f]
		if str(on).lower() == 'auto':
			on = not measures(f, entry)
		out[f] = not is_off(on) and f in available
	return out


def measures(name, entry):
	"""Whether the pixel filter NAME (clouds, water, snow, aerosols) removes what the variable of ENTRY measures: the
	filter 'auto' is off for it (MEASURES, and the aerosols of the water of Landsat, WATER_AS_AEROSOLS)."""
	index = entry.get('index')
	return index in MEASURES.get(name, ()) or (
		name == 'aerosols' and index in MEASURES['water'] and entry.get('sensor') in WATER_AS_AEROSOLS)


def conflicts(entry, quality=None):
	"""Filters on for ENTRY that remove what its variable measures (e.g. snow for NDSI)."""
	on = filters(entry, quality)
	return [f for f in FILTERS if on[f] and measures(f, entry)]

_band_names = {}


def number(v, default):
	"""Number of a field of the catalog ('#' or missing = DEFAULT)."""
	try:
		return float(v)
	except (TypeError, ValueError):
		return default


def band_names(entry):
	"""Band names of the images of the collection of ENTRY."""
	if entry['sensor'] == 'Landsat':
		return list(LANDSAT_89.values())
	col = entry['col']
	if col not in _band_names:
		_band_names[col] = ee.ImageCollection(col).first().bandNames().getInfo()
	return _band_names[col]


def parse_formula(entry):
	"""(kind, bands) of the formula of ENTRY: ('nd', [b1, b2]) for N(b1,b2), ('scf', [green, nir, swir1]) for
	SCF(green,nir,swir1), ('twi', [elevation, upstream area]) for TWI(elv,upa) (the topographic wetness index of
	MERIT Hydro, a fixed layer computed from two bands of its image: see TWI), ('static', [band]) for the other fixed
	layers (elevation, slope, WorldClim: a band of an image, see variable.is_static), else ('expr', {name: band}) with
	the band of every name of the expression (matched without case)."""
	if is_twi(entry):  # the bands of an image, as written in the formula: no need to ask Earth Engine
		ft = entry['ft'].strip()
		return 'twi', [b.strip() for b in ft[ft.index('(') + 1:-1].split(',')]
	if entry.get('static'):
		return 'static', [entry['band']]
	if is_cf(entry):  # the band of the cloud flags (cs_cdf of Sentinel-2 comes from Cloud Score+, not from the images)
		return 'cf', [entry['ft'].strip()[3:-1].strip()]
	if is_scf(entry) and entry['sensor'] in ('Modis', 'Sentinel-2'):  # the bands as written in the formula (the daily
		# snow product of MODIS; green, NIR and SWIR1 of Sentinel-2): no need to ask Earth Engine
		ft = entry['ft'].strip()
		return 'scf', [b.strip() for b in ft[ft.index('(') + 1:-1].split(',')]
	ft = entry['ft'].strip()
	names = band_names(entry)
	lower = {b.lower(): b for b in names}

	def band(name):
		b = lower.get(name.strip().lower())
		if b is None:
			raise ValueError(f"band {name.strip()} of the formula {ft} of {entry['index']} ({entry['sensor']}) "
			                 f"not found; bands: {', '.join(names)}")
		return b

	if ft.startswith('N(') and ft.endswith(')'):
		return 'nd', [band(b) for b in ft[2:-1].split(',')]
	if is_scf(entry) and ft.endswith(')'):
		return 'scf', [band(b) for b in ft[ft.index('(') + 1:-1].split(',')]
	return 'expr', {name: band(name) for name in set(re.findall(r'[A-Za-z_][A-Za-z0-9_]*', ft))}


def quality_mask(img, entry, quality):
	"""Mask of the pixels of an image of the collection of ENTRY that pass the pixel filters of QUALITY
	(None = no mask)."""
	sensor, col = entry['sensor'], entry['col']
	on = filters(entry, quality)
	masks = []
	ndsi = snow_ndsi_of(entry, quality)
	if ndsi is not None:  # also the snow that the QA band misses
		green, swir1, scale, offset = SNOW_NDSI[sensor]
		refl = img.select([green, swir1]).multiply(scale).add(offset)
		masks.append(refl.normalizedDifference([green, swir1]).lt(ndsi))
	zenith = view_zenith_of(entry, quality)
	if zenith is not None:  # the pixels seen far from the nadir (the daily surface reflectance of MODIS)
		band, factor = VIEW_ZENITH[col]
		masks.append(img.select(band).multiply(factor).lte(zenith))
	permanent = permanent_water_of(entry, quality)  # the permanent water instead of the flags of each image
	if sensor == 'Sentinel-2':
		scl = img.select('SCL')
		for f, classes in S2_SCL.items():
			if not on[f] or (f == 'water' and permanent):
				continue
			if f == 'clouds' and quality.get('cloud_score') is not None:
				masks.append(img.select('cs_cdf').gte(quality['cloud_score']))
			else:
				masks.append(scl.remap(classes, [0] * len(classes), 1))
	elif sensor == 'Landsat':
		qa = img.select('QA_PIXEL')
		if reads_saturated(entry):
			masks.append(img.select('saturated').eq(0))
		if on['clouds']:
			masks.append(bits(qa, 1, 4).eq(0))  # dilated cloud, cirrus, cloud, cloud shadow
		if on['snow']:
			masks.append(bits(qa, 5).eq(0))
		if on['water'] and not permanent:
			masks.append(bits(qa, 7).eq(0))
		if on['aerosols']:
			masks.append(bits(img.select('SR_QA_AEROSOL'), 6, 7).neq(3))  # aerosol level 3 = high
	else:
		product = PRODUCTS.get(product_of(entry), {})
		for b, vmax, vmin in valid_ranges(product):
			masks.append(img.select(b).lte(vmax))
			if vmin is not None:
				masks.append(img.select(b).gte(vmin))
		masks += [product[f](img) for f in FILTERS if on[f] and not (f == 'water' and permanent)]
	if permanent:
		masks.append(permanent_land(number(entry.get('m'), 0) >= COARSE))
	if not masks:
		return None
	mask = masks[0]
	for m in masks[1:]:
		mask = mask.And(m)
	return mask


def dark_water(entry):
	"""Whether the reflectances below 0 count as 0 in the normalized difference of ENTRY: the NDWI. The atmospheric
	correction leaves the near infrared of clear water slightly below 0, and normalizedDifference of Earth Engine gives no
	data where a band is negative: the clearest water had no NDWI (84 ha of the lagoon of Fuente de Piedra in the spring
	of 2018, in every image of Landsat). With 0, its NDWI is 1, water; a pixel with both bands at 0 still has no data. Only
	the open-water NDWI (green and near infrared: Sentinel-2 and Landsat); that of MODIS measures the water of the leaves."""
	return entry.get('index') == 'NDWI' and entry.get('sensor') in ('Sentinel-2', 'Landsat')


def of_water(entry):
	"""Whether the variable of ENTRY is of the water itself (the chlorophyll, the open-water NDWI...: MEASURES), so that the land
	has no meaning in it: what the warnings say of its pixels. Not the NDWI of MODIS, the water of the leaves."""
	return bool(entry) and measures('water', entry) and (entry.get('index') != 'NDWI' or dark_water(entry))


OPEN_SEA_KM = 5  # about a pixel of the Chl-a of MODIS (4.6 km): nearer to the land, the pixel may have a part of it


def open_sea_only(entry):
	"""Whether the variable of ENTRY is made for the open sea: the Chl-a of MODIS. Its algorithm takes the ratio of blue and green
	for chlorophyll, so the sediments, the dissolved organic matter and the bottom of the coastal and inland waters pass for it
	(Soja-Woźniak et al. 2014, https://doi.org/10.1117/1.JRS.8.083605, in the Baltic), and the light of the land reaches the
	sensor from pixels of water even 36 km offshore (Bulgarelli & Zibordi 2018, https://doi.org/10.1016/j.rse.2017.12.021).
	See services.open_sea."""
	return bool(entry) and entry.get('index') == 'Chl-a' and entry.get('sensor') == 'Modis'


def denominator_mask(entry, data, names):
	"""Mask of the pixels of DATA (the reflectance of an image; NAMES, {name of the formula: its band}) where the
	formula of ENTRY has a meaning: those whose 'denominator' is at least its 'min_denominator' (the EVI and the MSI of
	Sentinel-2 and Landsat, the CLre, the CLreB7 and the NDCI), or None if the entry has none.

	The denominator of the EVI, NIR + 6 red - 7.5 blue + 1, is about 0.8 or more on vegetation, soil and water, but
	the blue term takes it to 0 and below on bright targets that the pixel filters miss (above all, snow in the
	shadow of the relief, which the SCL gives its class 2, dark or shaded areas, not 11, snow; and clouds). There the EVI explodes: where it is 0, the rounding of the
	floating point left about 1e-16, an EVI of up to -4e14 in one pixel and a mean of -209 million in the whole Sierra Nevada
	(17 November to 2 December 2021). And below 0 the snow, whose red is above its NIR, gets a positive EVI, like that
	of vegetation, so a range of valid values would not take it away. The threshold, 0.5, is of MonitorEO: in Sierra
	Nevada, below it the EVI is far from the EVI2 (Jiang et al. 2008, without blue) and almost all the pixels are snow
	(NDSI of at least 0.4). It keeps the EVI from exploding, whatever the pixel filters (also with that of snow off); it is
	not a filter of snow: that with a denominator above 0.5 stays, with an EVI too high (quality snow_ndsi removes it).

	The CLre and the CLreB7 (over B5) and the MSI (over the NIR) are ratios to one reflectance, near 0 on dark pixels
	(forests on slopes in the shadow, in winter; water). Theirs is 0.01: the uncertainty of a surface reflectance ρ is of
	the order of 0.005 + 0.05 ρ (Vermote & Kotchenova 2008, https://doi.org/10.1029/2007JD009662), more than half of a
	reflectance of 0.01, so that below it the ratio is noise. The mean CLre of an area of Peneda-Gerês (15 November 2021
	to 31 January 2022) goes from 5.0 to 1.3 without 5.7 % of its pixels.

	The NDCI, a normalized difference of B5 and B4, does not explode (it is between -1 and 1), but in clear, dark water
	both bands are near 0 and it is noise, often far below 0: -0.56 was the mean of 16 km2 of the Mar Menor in November
	2021. Its least sum is 0.02, a mean reflectance of 0.01, as above."""
	if entry.get('min_denominator') is None:
		return None
	return data.expression(entry['denominator'], names).gte(entry['min_denominator'])


def _with_toa(col, col_id, region, start, end):
	"""Images of COL (of the Landsat or Sentinel-2 collection COL_ID) with the bands toa_green and toa_swir1 (TOA
	reflectance) of the same scene in the TOA collection (the scenes without it are left out)."""
	toa_id, bands = SCF_TOA[col_id]
	scale = SCF_TOA_SCALE.get(toa_id)
	toa = ee.ImageCollection(toa_id).filterBounds(region).filterDate(start, end)
	same = ee.Filter.equals(leftField='system:index', rightField='system:index')
	joined = ee.ImageCollection(ee.Join.saveFirst('toa').apply(col, toa, same))

	def add(i):
		bands_toa = ee.Image(ee.Image(i).get('toa')).select(bands, ['toa_green', 'toa_swir1'])
		return ee.Image(i).addBands(bands_toa.multiply(scale) if scale else bands_toa)

	return joined.map(add)


def _next_month(month):
	"""The first day of the month after MONTH ('YYYY-MM')."""
	y, m = int(month[:4]), int(month[5:7])
	return f'{y + m // 12}-{m % 12 + 1:02d}-01'


def duplicated_spans(start, end):
	"""The parts of the period from START to END (excluded, 'YYYY-MM-DD'), in order: [(first day, day after the last,
	whether it is of the months of DUPLICATED)]."""
	out, day = [], start
	for first, last in DUPLICATED:
		a, b = max(first + '-01', start), min(_next_month(last), end)
		if a >= b:
			continue
		if day < a:
			out.append((day, a, False))
		out.append((a, b, True))
		day = b
	return out + ([(day, end, False)] if day < end else [])


def is_optical_depth(collection, bands):
	"""Whether BANDS (a list of names) of COLLECTION (its ID) are the aerosol optical depth of MODIS, not another band of
	AEROSOLS_COL (its water vapour, Column_WV)."""
	return str(collection) == AEROSOLS_COL and bool(bands) and all(str(b).startswith('Optical_Depth') for b in bands)


def is_neutral(collection, bands):
	"""Whether the changes of BANDS of COLLECTION (data given by their ID) have the neutral colours of those of the catalog
	(trends.NEUTRAL): the aerosol optical depth (is_optical_depth) and the albedo of MODIS, without its quality bands."""
	return is_optical_depth(collection, bands) or (
		str(collection) == ALBEDO_COL and bool(bands) and all(str(b).startswith('Albedo_') for b in bands))


def _newest_production(col):
	"""The images of COL (of AEROSOLS_COL) without those of a granule (day and tile) that has a newer production."""
	def granule(img):
		parts = ee.String(img.get('system:index')).split('_')
		return img.set({'granule': parts.slice(1, 3).join('_'), 'production': ee.Number.parse(parts.get(4))})

	col = col.map(granule)
	newer = ee.Filter.And(ee.Filter.equals(leftField='granule', rightField='granule'),
	                      ee.Filter.lessThan(leftField='production', rightField='production'))
	return ee.ImageCollection(ee.Join.inverted().apply(col, col, newer))


def aerosols_collection(region, start, end):
	"""The images of AEROSOLS_COL over REGION between START and END (excluded), without those of an older production of
	the same granule (see DUPLICATED) nor those of the tiles of the poles, unless REGION reaches them (POLAR_TILES)."""
	col = ee.ImageCollection(AEROSOLS_COL).filterBounds(region)
	for tiles, (south, north) in POLAR_TILES.items():
		reached = region.intersects(ee.Geometry.BBox(-180, south, 180, north), 1000)
		# a text that no index has when the region reaches them: nothing is left out
		col = col.filter(ee.Filter.stringContains('system:index', ee.Algorithms.If(reached, 'none', tiles)).Not())
	out = None
	for a, b, twice in duplicated_spans(start, end):
		part = col.filterDate(a, b)
		part = _newest_production(part) if twice else part
		out = part if out is None else out.merge(part)
	return out if out is not None else col.filterDate(start, end)


def water_only_mask(entry, img):
	"""Mask of the pixels of the image IMG that are water, for a formula that only has a meaning on it ('water_only' of
	ENTRY, its green and near infrared bands: the Chl-a of Sentinel-2), or None: those whose green is above their near
	infrared, an NDWI above 0 (McFeeters 1996), also where the atmospheric correction leaves the near infrared of clear water
	below 0 (normalizedDifference gives no data there). Compared in the lakes of Sierra Nevada over 2500 m (July to October of
	2021 to 2023, Google Earth Engine): in their inner pixels it keeps 85 % of the clear observations, the class water of
	the SCL only 29 %, and none of them is permanent water of the JRC Global Surface Water (water in at least 50 % of the
	observations: ice covers them for months). In the Bay of Malaga (April 2025) it leaves 2 % of the observations of the land,
	dark or shaded surfaces."""
	if not entry.get('water_only'):
		return None
	green, nir = entry['water_only']
	return img.select(green).gt(img.select(nir))


def saturated(img, aliases, entry):
	"""IMG (an image of a Landsat collection, with its own band names; ALIASES, {band: name in the formulas}) with the band
	saturated: 1 in the pixels with a band of the formula of ENTRY saturated or out of its range (see MAX_SR), 0 in the
	others. From the values of the product, before harmonize changes them."""
	bit = RADSAT_57 if aliases is LANDSAT_57 else RADSAT_89
	band = {name: b for b, name in aliases.items()}
	kind, bands = parse_formula(entry)
	used = sorted(set(bands if kind == 'nd' else bands.values()))
	out = img.select('QA_RADSAT').bitwiseAnd(sum(1 << bit[n] for n in used if n in bit)).neq(0)
	for n in used:
		if n in REFLECTANCE['Landsat']:
			out = out.Or(img.select(band[n]).gt(MAX_SR))
	return img.addBands(out.toUint8().rename('saturated'))


def reads_saturated(entry):
	"""Whether the pixels of the Landsat variable ENTRY with a saturated band are removed (see KEEP_SATURATED)."""
	return entry['sensor'] == 'Landsat' and not is_cf(entry) and entry.get('index') not in KEEP_SATURATED


def raw_collection(entry, region, start, end, quality):
	"""Images of the collection of ENTRY over REGION between START and END (excluded), with the band names of the
	formulas, filtered by the scene cloud cover if asked (and, for the SCF, with its scene filter and the TOA
	bands)."""
	sensor = entry['sensor']
	prop = SCENE_CLOUDS.get(sensor)
	scene = quality.get('scene_clouds')

	def scene_filter(col):
		return col.filter(ee.Filter.lte(prop, scene)) if prop and scene is not None else col

	if sensor == 'Landsat':
		scf = is_scf(entry)
		harm = harmonize(quality) and not no_harmonize(entry)
		cols = []
		parts = landsat_parts(quality)
		spans = []
		if landsat7_mode(quality) == 'fill':  # its steps, maybe many: one collection with a filter of dates, not a merge of each
			fill = [p for p in parts if p[0] == LANDSAT7['collection'] and p[2]]
			parts = [p for p in parts if p not in fill]
			spans = [(max(start, a), min(end, z)) for _, _, a, z in fill if max(start, a) < min(end, z)]
			if spans:
				parts.append((fill[0][0], fill[0][1], spans[0][0], spans[-1][1]))
		for i, (col_id, aliases, first, last) in enumerate(parts):
			end_l = min(end, last) if last else end
			start_l = max(start, first) if first else start
			if end_l <= start_l:
				continue
			c = scene_filter(ee.ImageCollection(col_id).filterBounds(region).filterDate(start_l, end_l))
			if col_id in FAULTY:
				c = c.filter(ee.Filter.eq(*FAULTY_FLAG).Not())
				for a, z in (FAULTY_SNOW if entry['index'] in KEEP_SATURATED else FAULTY)[col_id]:
					if start_l < z and end_l > a:
						c = c.filter(ee.Filter.date(a, z).Not())
			if len(spans) > 1 and i == len(parts) - 1:
				c = c.filter(ee.Filter.Or(*[ee.Filter.date(a, z) for a, z in spans]))
			if scf:
				c = c.filter(ee.Filter.lt('CLOUD_COVER', SCF['scene_clouds']))
			own = ['saturated'] if reads_saturated(entry) else []
			if own:
				c = c.map(lambda i: saturated(ee.Image(i), aliases, entry))
			c = c.select(list(aliases) + own, list(aliases.values()) + own)
			if harm and col_id in HARMONIZE_OF:  # Landsat 5 and 7 as Landsat 8 and 9
				c = _harmonized(c, HARMONIZE_OF[col_id])
			if 'SR_QA_AEROSOL' not in aliases:  # Landsat 5 and 7 have no aerosol QA: nothing is removed
				c = c.map(lambda i: i.addBands(ee.Image.constant(0).toUint8().rename('SR_QA_AEROSOL')))
			if scf:
				c = _with_toa(c, col_id, region, start_l, end_l)
			cols.append(c)
		col = cols[0]
		for c in cols[1:]:
			col = col.merge(c)
		return col
	if entry['col'] == AEROSOLS_COL:
		return aerosols_collection(region, start, end)
	col = scene_filter(ee.ImageCollection(entry['col']).filterBounds(region).filterDate(start, end))
	if entry.get('hours'):  # only the images of some hours of the day (the night of ECOSTRESS)
		col = solar_hours(col, entry['hours'])
	if entry['col'] in GAP_FILLED:  # the gap-filled images, and those of the collection after the last of them
		from . import catalog
		filled = GAP_FILLED[entry['col']]
		last = ee.Date(catalog.load()['collections'][filled]['end']).millis()  # as the references (see GAP_FILLED)
		col = scene_filter(ee.ImageCollection(filled).filterBounds(region).filterDate(start, end)).filter(
			ee.Filter.lte('system:time_start', last)).merge(col.filter(ee.Filter.gt('system:time_start', last)))
	if sensor == 'Sentinel-2' and is_scf(entry):  # the SCF: its scene filter, Cloud Score+ always (its fixed clouds),
		# only the bands it reads (the scenes of 2017 do not all have their bands in the same order) and the TOA bands
		_, used = parse_formula(entry)
		col = col.filter(ee.Filter.lt(SCENE_CLOUDS[sensor], SCF['scene_clouds']))
		col = col.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf'])
		col = col.select(list(dict.fromkeys(used + RGB[sensor][0] + ['SCL', 'cs_cdf'])))
		return _with_toa(col, entry['col'], region, start, end)
	if sensor == 'Sentinel-2' and filters(entry, quality)['clouds'] and quality.get('cloud_score') is not None:
		col = col.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf'])
	return col


def collection(entry, region, start, end, quality=None, resample=None, rgb=False):
	"""Collection of single band images ('value', float) of the variable of ENTRY over REGION between START and END
	(dates 'YYYY-MM-DD', END excluded), with the quality masks of QUALITY (see QUALITY) and, if given, the
	resampling method RESAMPLE ('bilinear' or 'bicubic') of the bands when the output pixels are smaller. With RGB,
	each image also has the bands red, green and blue of its true colour on the same pixels (see RGB and _with_rgb)."""
	if rgb and rgb_of(entry) is None:
		raise _no_rgb(entry)
	quality = dict(defaults(entry), **(quality or {}))
	scale = number(entry.get('scale'), 1.0)
	offset = number(entry.get('offset'), 0.0)
	kind, bands = parse_formula(entry)
	check_harmonize(entry, quality)  # before the SCF and the CF too: Landsat only, and its reflectances
	check_landsat7(entry, quality)
	if kind == 'scf':
		return scf_collection(entry, region, start, end, quality, resample, rgb)
	if kind == 'cf':
		return cf_collection(entry, region, start, end, quality, rgb)
	used = list(bands) if kind == 'nd' else sorted(set(bands.values()))
	check_topographic(entry, quality)
	check_snow_ndsi(entry, quality)
	check_view_zenith(entry, quality)
	topo = topographic(quality)

	def compute(img):
		img = ee.Image(img)
		data = img.select(used).multiply(scale).add(offset)
		if resample:
			data = data.resample(resample)
		mask = quality_mask(img, entry, quality)
		if mask is not None:
			data = data.updateMask(mask)
		if topo:
			data = correct_topography(data, img, region)
		if kind == 'nd':
			if dark_water(entry):
				data = data.max(0)
			names = {b: data.select(b) for b in bands}
			out = data.normalizedDifference(bands)
		else:
			names = {name: data.select(b) for name, b in bands.items()}
			out = data.expression(entry['ft'], names)
		valid = denominator_mask(entry, data, names)
		if valid is not None:
			out = out.updateMask(valid)
		water = water_only_mask(entry, img)
		if water is not None:
			out = out.updateMask(water)
		out = out.toFloat().rename('value')
		if rgb:
			out = _with_rgb(img, out, entry, resample, region if topo else None)
		return out.copyProperties(img, ['system:time_start'])

	return raw_collection(entry, region, start, end, quality).map(compute)


def scf_collection(entry, region, start, end, quality, resample=None, rgb=False):
	"""Collection of single band images ('value', float) of the snow of the SCF (see SCF): 100 where a valid
	observation has snow, 0 where it has none, masked where there is no valid observation (with RGB, also its true
	colour on those pixels). Landsat and Sentinel-2 differ only in the sun of the scene and in the bands of their
	clouds and water."""
	if entry['sensor'] == 'Modis':
		return _modis_scf_collection(entry, region, start, end, quality, resample, rgb)
	s2 = entry['sensor'] == 'Sentinel-2'
	_, (green, nir, swir1) = parse_formula(entry)
	scale = number(entry.get('scale'), 1.0)
	offset = number(entry.get('offset'), 0.0)
	dem = ee.Image(SCF['dem'])
	high = dem.gte(SCF['min_elevation'])

	def compute(img):
		img = ee.Image(img)
		sr = img.select([green, nir, swir1]).multiply(scale).add(offset)
		toa = img.select(['toa_green', 'toa_swir1'])
		if resample:
			sr, toa = sr.resample(resample), toa.resample(resample)
		g, n, s = sr.select(green), sr.select(nir), sr.select(swir1)
		snow_sun = g.subtract(s).divide(g.add(s)).gte(SCF['ndsi']).And(g.gt(SCF['green'])).And(n.gt(SCF['nir']))
		tg, ts = toa.select('toa_green'), toa.select('toa_swir1')
		snow_shade = tg.subtract(ts).divide(tg.add(ts)).gte(SCF['ndsi']).And(tg.gte(SCF['toa_green']))
		if s2:  # the mean sun of the scene; its fixed filters (SCF_FILTERS): Cloud Score+ and the water of the SCL
			azimuth = ee.Number(img.get('MEAN_SOLAR_AZIMUTH_ANGLE'))
			zenith = ee.Number(img.get('MEAN_SOLAR_ZENITH_ANGLE'))
			clear = img.select('cs_cdf').gte(SCF['cloud_score'])
			water = S2_SCL['water']
			dry = img.select('SCL').remap(water, [0] * len(water), 1)
		else:  # the sun of the scene; its fixed filters (SCF_FILTERS): the clouds and the water of QA_PIXEL
			azimuth = ee.Number(img.get('SUN_AZIMUTH'))
			zenith = ee.Number(90).subtract(ee.Number(img.get('SUN_ELEVATION')))
			qa = img.select('QA_PIXEL')
			clear = bits(qa, 3).eq(0).And(bits(qa, 9).eq(0))
			dry = bits(qa, 7).eq(0)
		lit = ee.Terrain.hillShadow(dem, azimuth, zenith, SCF['shadow_reach'], True)
		shade = lit.Not()
		valid_sun = lit.And(clear).And(dry).And(snow_sun.mask())
		valid_shade = shade.And(high).And(clear.unmask(0)).And(snow_shade.mask())
		snow = snow_sun.unmask(0).And(lit).Or(snow_shade.unmask(0).And(shade))
		valid = valid_sun.unmask(0).Or(valid_shade.unmask(0))
		out = snow.multiply(100).updateMask(valid).toFloat().rename('value')
		if rgb:
			out = _with_rgb(img, out, entry, resample)
		return out.copyProperties(img, ['system:time_start'])

	return raw_collection(entry, region, start, end, quality).map(compute)


def _modis_scf_collection(entry, region, start, end, quality, resample=None, rgb=False):
	"""The images of the SCF of MODIS (see SCF): 100 where NDSI_Snow_Cover >= 100 x SCF['ndsi'], 0 below, masked where
	the daily snow product has a flag (clouds, water, night...: its fixed filters and the valid range of PRODUCTS)."""
	if rgb:
		raise _no_rgb(entry)
	_, (band,) = parse_formula(entry)

	def compute(img):
		img = ee.Image(img)
		ndsi = img.select(band)
		if resample:
			ndsi = ndsi.resample(resample)
		snow = ndsi.gte(SCF['ndsi'] * 100).multiply(100)
		mask = quality_mask(img, entry, quality)
		out = (snow.updateMask(mask) if mask is not None else snow).toFloat().rename('value')
		return out.copyProperties(img, ['system:time_start'])

	return raw_collection(entry, region, start, end, quality).map(compute)


def cf_collection(entry, region, start, end, quality, rgb=False):
	"""Collection of single band images ('value', float) of the clouds of the cloud frequency (CF): 100 where the cloud
	flags of an image say cloud, 0 where they say clear, masked where the image has no data. MODIS: state_1km bits 0-1
	cloudy (1) or mixed (2); Sentinel-2: Cloud Score+ cs_cdf below CF_CLOUD_SCORE; Landsat: QA_PIXEL bit 3 (cloud) or
	bit 9 (medium or high cloud confidence), without the fill pixels (bit 0). With RGB, also the true colour of each
	image on those pixels (no pixel filters: the clouds are in it)."""
	sensor = entry['sensor']
	if sensor == 'Sentinel-2':
		col = ee.ImageCollection(entry['col']).filterBounds(region).filterDate(start, end)
		col = col.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf'])

		def compute(img):
			img = ee.Image(img)
			return img.select('cs_cdf').lt(CF_CLOUD_SCORE).multiply(100)
	elif sensor == 'Landsat':
		col = raw_collection(entry, region, start, end, quality)

		def compute(img):
			img = ee.Image(img)
			qa = img.select('QA_PIXEL')
			cloud = bits(qa, 3).eq(1).Or(bits(qa, 9).eq(1))
			return cloud.multiply(100).updateMask(bits(qa, 0).eq(0))
	else:  # MODIS
		col = ee.ImageCollection(entry['col']).filterBounds(region).filterDate(start, end)
		zenith = view_zenith_of(entry, quality)  # the daily MOD09GA, MYD09GA: the pixels seen near the nadir

		def compute(img):
			img = ee.Image(img)
			state = bits(img.select('state_1km'), 0, 1)
			out = state.eq(1).Or(state.eq(2)).multiply(100)
			if zenith is not None:
				band, factor = VIEW_ZENITH[entry['col']]
				out = out.updateMask(img.select(band).multiply(factor).lte(zenith))
			return out

	def value(img):
		out = compute(img).toFloat().rename('value')
		if rgb:
			out = _with_rgb(img, out, entry)
		return out.copyProperties(ee.Image(img), ['system:time_start'])

	return col.map(value)
