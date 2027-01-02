"""Help of the options of the MonitorEO panel, shown by their buttons ⓘ: short texts in English (rich text of Qt),
each ending with a link to the section of the manual (the English pages of the wiki of the repository) that explains
it. The help of the variable and of the pixel filters also describes the variable chosen (variable_help,
filters_help), with the references of its formula and of its data (monitoreo.references), with their DOIs; that of
the data of Earth Engine given by their ID, what services.describe_asset read of them (data_help, data_summary)."""

from . import deps

deps.setup_path()
from monitoreo import about, references, sensors, services  # noqa: E402
from monitoreo import variable as variables  # noqa: E402

MANUAL = f'{about.MANUAL}/QGIS-plugin'  # the English page of the plugin in the wiki
# the Colour range of the maps of a group (dock.ColourRange): how their colour ramp is stretched, as in every tool
COLOUR_RANGE = ('<p>Between which values the colour ramp is spread: by default from the <b>percentile 1</b> to the '
                '<b>percentile 99</b> of the values of the map over the region (the first colour for the lowest 1 %, '
                'the last one for the highest 1 %), each map with its own. Change the two percentiles (e.g. 5 and 95 for '
                'more contrast, 0 and 100 for the whole range), or write a <b>min</b> and a <b>max</b> (in the unit of '
                'the map) to give the range yourself; with only one of them, the other end comes from its '
                'percentile.</p>'
                '<p>The legend of the layer and its metadata (Layer Properties → Information) say the range and how it '
                'was stretched. The categorical layers (land cover, ECOREGION, BIOME) keep the colour of each class, and '
                'the burn severity its classes and its fixed range of the RBR.</p>')
FILTER_NAMES = {'clouds': 'clouds', 'water': 'water', 'snow': 'snow', 'aerosols': 'aerosols'}
MEASURED = {'water': 'water', 'snow': 'snow', 'aerosols': 'aerosols'}


def esc(text):
	"""TEXT for the rich text of Qt."""
	return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def cite_html(refs, credits=(), title='References'):
	"""The references REFS (dictionaries of monitoreo.references) and the credits of the data as rich text, with the
	links of their DOIs."""
	if not refs:
		return ''
	link = lambda url: f' <a href="{esc(url)}">{esc(url)}</a>' if url else ''
	items = ''.join(f"<li>{esc(r['citation'])}{link(r.get('url'))}</li>" for r in refs)
	return f'<p><b>{title}</b></p><ul>{items}</ul>' + (f"<p>{esc(' · '.join(credits))}</p>" if credits else '')


def disclaimer_html():
	"""The disclaimer of every tool of MonitorEO (monitoreo.about.DISCLAIMER) as rich text, in the language of the
	plugin, with the link to its section of the manual."""
	from .i18n import lang
	return f'<b>{esc(about.DISCLAIMER_TITLE[lang()])}:</b> {esc(about.DISCLAIMER[lang()])} ' \
	       f'<a href="{esc(about.LIMITATIONS[lang()])}">Manual</a>'


def method_references(name):
	"""The references of a method of the catalog (trends, burn_severity, rbr)."""
	from monitoreo import catalog
	return [references.get(i) for i in catalog.load()['methods'].get(name, [])]


def manual(page):
	"""Link to PAGE of the wiki (an English page, with the anchor of its section: 'Concepts#regions')."""
	return f'<p><a href="{about.MANUAL}/{page}">More in the manual</a></p>'


# The bands with classes or bit flags, in the words of the panel: the note of services.describe_asset on them names the
# metric mode, which the panel does not offer (dock.METRICS). One text for the help of Band and for that of the data
# read (data_help).
CLASSES = ('Bands with classes or bit flags (land cover, quality) are codes, not quantities: their mean or median mean '
           'nothing; use the <b>Minimum</b> or the <b>Maximum</b>.')

# the standard deviation and the coefficient of variation as metrics of the images (of any variable: composite.METRICS)
SPREAD_HELP = ('<p>The <b>Standard deviation</b> (in the unit of the variable) and the <b>Coefficient of variation</b> '
               '(100 × standard deviation / mean, in %) measure how much the images of each pixel vary over time. The '
               'coefficient of variation compares the variability of places or variables with different means; it '
               'has a meaning for variables with a true zero and positive values (precipitation, NDVI of vegetation, '
               'albedo), not with a mean near 0 (an index around 0, a temperature in °C), and none where the mean is '
               '0.</p>' + cite_html(method_references('cv')))

HELP = {
	'project':
		'<p><b>Empty</b>: the computations run in Earth Engine with the <b>shared account of MonitorEO</b>, with no '
		'sign-in and no Earth Engine account of your own. With it you cannot export to Google Drive: the GeoTIFFs are '
		'downloaded to this computer.</p>'
		'<p>With <b>your Google Cloud project</b> registered in Earth Engine, the computations run with your Google '
		'account and count in the quota of that project; then you can also export to your Google Drive. It is '
		'remembered for the next time.</p>'
		'<p><b>Authenticate…</b> opens the browser to sign in with your Google account, once on each computer (as '
		'<code>earthengine authenticate</code>); it is only needed to use your project. <b>Connect</b> checks that '
		'the connection works; it is not required, because each computation connects by itself.</p>'
		'<p><b>Projects…</b> lists your Google Cloud projects registered in Earth Engine, to choose one (it also '
		'opens after <b>Authenticate…</b>). Google does not let MonitorEO list all your projects, so it shows those it '
		'finds (that of <code>earthengine set_project</code>, of the Google Cloud CLI, the <code>ee-</code> project '
		'that the registration of Earth Engine creates, those of BigQuery), each one checked in Earth Engine without '
		'computing. If yours is not there, write it. To register one: '
		'<a href="https://code.earthengine.google.com/register">code.earthengine.google.com/register</a>.</p>'
		'<p>With the <b>shared account</b> each user has research EECUs (the compute of Earth Engine) for each month, '
		'only for research: who spends them cannot compute with it until the next month. MonitorEO warns when Earth '
		'Engine has put the project in <b>restricted mode</b> (its noncommercial compute quota spent: computations are '
		'slow and may fail with too many requests).</p>'
		+ manual('Earth-Engine-account#3-your-project-in-monitoreo'),
	'region':
		'<p>What is computed over:</p><ul>'
		'<li><b>Layer</b>: the polygons of a layer of the project, the selected ones or, if there is no selection, all '
		'of them. Each polygon gives its own series.</li>'
		'<li><b>Map extent</b>: the rectangle seen in the map when the button of the computation is pressed.</li>'
		'<li><b>Protected area (WDPA)</b>: an area of the World Database on Protected Areas, searched by its '
		'name.</li>'
		'<li><b>Administrative unit</b>: a region, province or municipality of any country (levels 1 and 2 '
		'of FAO GAUL 2025), or a municipality of Spain (level 3, of the Instituto Geográfico Nacional), searched by its '
		'name.</li>'
		'<li><b>Country</b>: a whole country, by its ISO3 code (FAO GAUL 2025). Big: use MODIS or a coarse pixel.</li>'
		'<li><b>Ecoregion at the center of the map</b>: the RESOLVE 2017 ecoregion that contains the center of the '
		'view.</li>'
		'<li><b>Biome at the center of the map</b>: the RESOLVE 2017 biome (the union of its ecoregions) that '
		'contains the center of the view, only its part in the map extent: a whole biome spans continents. Zoom out '
		'for more of it, with MODIS or a coarse pixel. For its pixels in a country, choose the country and, in '
		'<b>Only the pixels where</b>, the layer BIOME with its class.</li>'
		'<li><b>Island at the center of the map</b>: the island of more than 1 km² (Global Islands, Sayre et al. '
		'2019) that contains the center of the view.</li>'
		'<li><b>Sea or ocean (IHO)</b>: a sea area of the International Hydrographic Organization (Marine Regions), '
		'searched by its name.</li>'
		'<li><b>Sea at the center of the map</b>: the sea area of the IHO that contains the center of the view.</li>'
		'<li><b>Burnt area (EFFIS)</b>: the official perimeter of a fire of the European Forest Fire Information '
		'System, searched in the map extent.</li>'
		'<li><b>Copernicus EMS activation</b>: the observed event (the burnt area...) of a rapid mapping activation of '
		'the Copernicus Emergency Management Service, by its code.</li>'
		'</ul><p>A region of more than 100,000 km² (a country, a biome, most seas) is a large area: its statistics, '
		'series and the layers of its maps are computed by default on pixels of 1 to 10 km (its export to Google Drive, '
		'on the pixels of the data).</p>' + manual('Concepts#regions'),
	'layer':
		'<p>Layer of polygons of the project, in any coordinate system. If it has selected features, only those are '
		'used; if not, all of them. Each polygon gives its own series (a line in the chart).</p>'
		'<p>Layers with more than 20,000 vertices are simplified before they are sent to Earth Engine.</p>'
		+ manual('Concepts#regions'),
	'name_field':
		'<p>Field with the name of each polygon, which identifies its series in the chart, the table and the CSV. '
		'If the layer has a field <b>name</b>, it is chosen by itself. Empty: the number of the feature in '
		'QGIS.</p>' + manual('Concepts#regions'),
	'wdpa':
		'<p>Write part of the name of a protected area and press <b>Search</b> (or Enter): the list <b>Area</b> brings '
		'up to 30 areas of the <a href="https://www.protectedplanet.net">WDPA</a> with that text in '
		'their name, with or without its accents (if none has it, those with the closest names: it takes some seconds). With '
		'<b>Ramsar only</b>, only the Ramsar sites (Wetlands of International Importance; those that the WDPA has only '
		'as points are not there).</p>'
		+ manual('QGIS-plugin#2-choose-the-region'),
	'admin':
		'<p>Write part of the name of an administrative unit, choose its level and, if you like, its country (ISO3 '
		'code, e.g. ESP), and press <b>Search</b> (or Enter): the list <b>Unit</b> brings up to 30 units with their full '
		'name and their code.</p><ul>'
		'<li><b>Level 1</b> (regions, states, provinces...) and <b>Level 2</b> (provinces, districts, '
		'municipalities...): the units of <a href="https://data.apps.fao.org">FAO GAUL 2025</a>, of any country, '
		'searched in Earth Engine, with or without accents.</li>'
		'<li><b>Level 3 · Municipalities (Spain)</b>: the municipalities of Spain of the '
		'<a href="https://www.ign.es">Instituto Geográfico Nacional</a> (its INSPIRE administrative units, licence '
		'CC BY 4.0 ign.es), found at once and without Earth Engine, by their name (in any case, with or without '
		'accents) or by their code of the INE (5 digits, e.g. 18134, Monachil). The country is Spain. Each entry tells '
		'the municipality, its province and its code of the INE; the results over it cite the IGN.</li></ul>'
		'<p>For <b>several units</b> at once (e.g. to compare two municipalities), press <b>Add</b> with each one chosen, '
		'searching again between them: the region is then those listed under <b>Unit</b>, all of one level, each with '
		'its row in the tables and its line in the charts. <b>Remove</b> takes out the one selected; <b>Clear</b>, all of '
		'them, and the region is again the one chosen in the list. The Earth '
		'Engine app opens the parameters of one unit only.</p>'
		+ manual('QGIS-plugin#2-choose-the-region'),
	'effis':
		'<p>Move the map to the fire, write its year if you like (and the least hectares) and press <b>Search</b> (or '
		'Enter): the list <b>Burnt area</b> brings up to 50 burnt areas of the <a '
		'href="https://forest-fire.emergency.copernicus.eu/">European Forest Fire Information System</a> (EFFIS, from '
		'2000) that touch the map extent, the largest first, with their place, first day and hectares (those before 2016 take '
		'some seconds more). If you know its <b>ID</b> (e.g. 8639, from a report or from the parameters of another analysis), write it under them and '
		'press Enter: it is chosen wherever the map is, and the map moves to it; several with commas are one region. Their '
		'perimeters are downloaded from EFFIS (without Earth Engine) and kept for 7 days; the results over them cite '
		'EFFIS. In the parameters, <code>{"effis_id": ID}</code>.</p>'
		+ manual('Concepts#regions'),
	'ems':
		'<p>The code of a rapid mapping activation of the <a href="https://mapping.emergency.copernicus.eu/">Copernicus '
		'Emergency Management Service</a> (e.g. EMSR686): the observed event of each of its areas of interest (AOI), '
		'from its grading product or, without one, its last delineation, downloaded without Earth Engine. AOI, '
		'monitoring and Product choose one area, one monitoring product or the kind of product. The results over it '
		'cite the activation. In the parameters, <code>{"ems": "EMSR686"}</code>.</p>'
		+ manual('Concepts#regions'),
	'sea':
		'<p>Write part of the name of an ocean or sea, in English (e.g. Alboran, Biscay, Mediterranean), and press '
		'<b>Search</b> (or Enter): the list <b>Sea</b> brings up to 30 of the 101 sea areas of the International '
		'Hydrographic Organization (its <i>Limits of Oceans and Seas</i>), with their area and their MRGID, found at '
		'once and without Earth Engine. They come from the <a href="https://doi.org/10.14284/699">intersect of the '
		'Exclusive Economic Zones and IHO sea areas</a> of Marine Regions (Flanders Marine Institute, licence CC BY '
		'4.0), and the results over them cite it.</p><ul>'
		'<li>The oceans are what is left of them out of their seas: the North Atlantic Ocean has neither the North '
		'Sea nor the Mediterranean, which is several sea areas (Alboran, Balearic, Tyrrhenian...); <b>Mediterranean '
		'Sea</b> (MRGID 1905) is all of them as one region.</li>'
		'<li>The seas are large areas: pixels of 1 to 10 km by default.</li>'
		'<li>Only some variables have data over the open sea: today the chlorophyll-a of MODIS (Chl-a). The others '
		'are of the land, and the results over a sea warn of it.</li></ul>'
		+ manual('Concepts#oceans-and-seas'),
	'country':
		'<p>The ISO3 code of a country (ESP, PRT, FRA...): the whole country, as the union of its regions of FAO GAUL '
		'2025. A country is big: compute with MODIS or with a coarse pixel.</p>' + manual('Concepts#regions'),
	'wdpa_area':
		'<p>The protected area over which it computes. Each entry tells its name, its designation, its country, its '
		'area and its WDPA ID.</p>'
		'<p>Look at the designation: the same name often has several designations (national park, natural park, SAC, '
		'SPA) with different boundaries.</p>'
		'<p>For <b>several areas</b> at once (e.g. a place and its control), press <b>Add</b> with each one chosen, searching '
		'again between them: the region is then those listed under <b>Area</b>, each with its row in the tables and its line '
		'in the charts (those of the same name, with their WDPA ID). <b>Remove</b> takes out the one selected; <b>Clear</b>, '
		'all of them, and the region is again the one chosen in the list.</p>' + manual('Concepts#regions'),
	'variable':
		'<p>Variable and sensor. Each entry tells the variable, the sensor, the pixel size and the Earth Engine '
		'collection. Sentinel-2 (10 or 20 m, surface reflectance: Level-2A) starts on 2017-03-28; Landsat (30 m), in 1984, '
		'and MODIS (from 250 m to 4.6 km), in 2000: for long series and trends, Landsat or MODIS.</p>',
	'period':
		'<p>First and last day, both included. Each sensor has its dates (see the help of <b>Variable</b>). If you '
		'check <b>Compare with</b>, this is the reference period.</p>'
		'<p>A period that ends before the first image of the data, falls between Landsat 5 and Landsat 8 or begins '
		'after today is refused, with their dates. One that begins before the first image (or ends, or even begins, '
		'after the last one of data that ended in the copy of the Earth Engine data catalog, which Earth Engine may '
		'have extended since) is computed with a warning, in the message bar and in the window of the result: those '
		'days may have no data. The windows and charts also say which data the values come from (<b>Data:</b> the Earth '
		'Engine collection and its product level).</p>'
		'<p><b>Whole record</b> puts the first and the last day of the images of the variable chosen (until today if they '
		'go on), after the copy of the Earth Engine data catalog of MonitorEO: from 1984 with Landsat, 2000 with MODIS and '
		'2017 with Sentinel-2. A trend needs many years; choosing a variable does not change the period by itself. The '
		'first and the last year may be incomplete: for annual values, a <b>Season</b> that both '
		'have, or whole years, are comparable.</p>'
		'<p>Long periods with Sentinel-2 over big areas take minutes: start with one year.</p>'
		+ manual('Concepts#period-and-season'),
	'compare':
		'<p>Check <b>other period</b> to compare it with the period above, the reference period:</p><ul>'
		'<li><b>Compute the time series</b> gives the mean of each part of the year (month, 16 days or year, '
		'according to the <b>Step</b>; not daily) in each period and their difference (other − reference).</li>'
		'<li><b>Add the layer to the map</b> adds the difference of the metric of the map, with the bands difference, '
		'reference and other.</li></ul>'
		'<p>The trends and the exports to Google Drive use only the reference period.</p>'
		+ manual('Concepts#comparison-of-two-periods'),
	'season':
		'<p>With the check box <b>only</b>, only the days between those two dates (MM-DD) of each year of the period '
		'count: from 06-01 to 09-30, the summer. It can cross the end of the year (from 11-01 to 02-28): then it '
		'counts in the year in which it starts.</p><p>It applies to everything: series, maps, trends, comparisons and '
		'exports.</p>'
		+ manual('Concepts#period-and-season'),
	'theme':
		'<p>First the theme, then its variables: <b>Vegetation</b> (NDVI, EVI, LAI, red-edge chlorophyll index CLre '
		'with B8 or CLreB7 with B7, water adjusted vegetation index WAVI, modified soil adjusted vegetation index '
		'MSAVI2, gross and net primary production GPP and NPP, the Tasseled Cap brightness, greenness and wetness TCB, '
		'TCG and TCW of Landsat, the canopy height of 2020 of ETH and the tree cover of 2000 of Hansen), <b>Water</b> (NDWI, LSWI, moisture stress index MSI, '
		'chlorophyll), <b>Snow</b> (NDSI, snow cover frequency, snow cover days), <b>Fire</b> (NBR, the burn date '
		'BURNDATE, and the burn severity of a fire: dNBR, RBR or RdNBR), '
		'<b>Energy and temperature</b> '
		'(land surface temperature of the day and of the night, albedo, evapotranspiration), <b>Atmosphere</b> (aerosols, cloud frequency), '
		'<b>Climate</b> (precipitation, temperature, water balance, drought indices PDSI and SPEI, WorldClim), '
		'<b>Terrain</b> (elevation, slope, aspect, topographic wetness index) and <b>Ecosystems</b> (the ecoregions and biomes of RESOLVE, categorical layers of '
		'classes). '
		'<b>All the variables</b> lists every one.</p>'
		'<p>A theme can have analyses of its own, shown only in it (and with <b>All the variables</b>): the '
		'<b>Burn severity of a fire</b>, in <b>Fire</b>.</p>'
		'<p>Two more themes compute data of Earth Engine outside the catalog of MonitorEO, instead of a variable: '
		'<b>Earth Engine data (by its ID)</b>, any image or collection of images of Earth Engine given by its ID, and '
		'<b>GEE Community Catalog</b>, the datasets of the '
		'<a href="https://gee-community-catalog.org">GEE Community Catalog</a> chosen by its themes. A collection of '
		'images with dates has maps, time series, trends and comparisons; a fixed image, only maps.</p>'
		+ manual('Concepts#variables'),
	'community_theme':
		'<p>The themes of the <a href="https://gee-community-catalog.org">GEE Community Catalog</a>: datasets shared by '
		'the community of Earth Engine as public assets (<code>projects/sat-io/open-datasets/...</code> and others), '
		'of population, elevation, soils, land cover, hydrology, vegetation, climate, fires... Each theme tells how '
		'many images and collections of images it has.</p>'
		'<p>MonitorEO keeps a copy of its index, so these lists need neither Earth Engine nor the internet. Its tables '
		'are not there: MonitorEO computes images.</p>'
		+ manual('QGIS-plugin#gee-community-catalog'),
	'community_dataset':
		'<p>The datasets of the theme by their title, each one an <i>image</i> or a <i>collection</i> of images (its '
		'tooltip gives its ID, provider and licence). Choosing one writes its ID in <b>Earth Engine ID</b> and reads it '
		'in Earth Engine (its bands).</p>'
		'<p>The index of the community catalog has no units, scale or offset of the bands: read them in the page of '
		'the dataset (the link under the options), which also says how to cite it, and write them in <b>Band '
		'scale</b>, <b>Band offset</b> and <b>Unit (UDUNITS)</b>.</p>'
		+ manual('Concepts#gee-community-catalog'),
	'asset':
		'<p>The ID of any image or collection of images of Earth Engine: the text between the quotes of '
		'<code>ee.Image(\'...\')</code> or <code>ee.ImageCollection(\'...\')</code> in the page of the dataset, e.g. '
		'<code>IDAHO_EPSCOR/TERRACLIMATE</code> (in the '
		'<a href="https://developers.google.com/earth-engine/datasets">Earth Engine data catalog</a>), '
		'<code>projects/sat-io/open-datasets/FABDEM</code> (in the GEE Community Catalog) or an asset of your project. '
		'Private assets need your own account (your project in <b>Project</b>), or to be shared with it.</p>'
		'<p><b>Read</b> reads in Earth Engine what it is (an image or a collection of images) and its bands and, for '
		'the Earth Engine data catalog, the units, scale and offset of each band, its licence and how to cite it. It '
		'reads metadata, without computing.</p>'
		'<p>It is computed like a variable over the region, with the period, the season, the metrics and the '
		'conditions of <b>Only the pixels where</b>, but without the pixel filters of MonitorEO (clouds, water, snow, '
		'aerosols) nor true colour: these data keep only their own mask. Several of its bands can be combined on each '
		'pixel, their sum or their mean (<b>Combine bands</b>). The results are named by the ID and the band (or the '
		'bands combined), have the unit given and cite the dataset as its record says.</p>'
		+ manual('QGIS-plugin#earth-engine-data-by-its-id'),
	'asset_band':
		'<p>The band that is computed (one; several with <b>Combine bands</b>). <b>Read</b> lists them, with their '
		'description, unit and pixel size in their tooltips; you can also write it (several separated by commas, to '
		'combine them, before Read). Choosing one fills its <b>Band scale</b>, <b>Band offset</b> and '
		'<b>Unit (UDUNITS)</b> as its record says.</p>'
		f'<p>{CLASSES}</p>'
		+ manual('QGIS-plugin#earth-engine-data-by-its-id'),
	'band_reducer':
		'<p>One band, or several combined into one value on each pixel:</p>'
		'<ul><li><b>Sum of the bands</b>: e.g. the 12 monthly bands of an image into the annual total, or the actual '
		'evapotranspiration and the climatic water deficit of TerraClimate into the potential one.</li>'
		'<li><b>Mean of the bands</b>: e.g. the depth bands of a soil property.</li></ul>'
		'<p>Each band is multiplied by the <b>Band scale</b> and the <b>Band offset</b> is added to it, then they are '
		'combined, only on the pixels where every band has data, on the pixels of the first band. The '
		'<b>Unit (UDUNITS)</b> is that of every band, so of their sum or mean: a sum of bands is not turned from a '
		'rate into a total (12 monthly bands in mm sum to mm; give mm, not mm month-1).</p>'
		+ manual('QGIS-plugin#earth-engine-data-by-its-id'),
	'asset_bands':
		'<p>The bands combined with <b>Combine bands</b>: check two or more of those that <b>Read</b> lists, with '
		'their pixel size. The first one checked gives the pixels of the result and fills the <b>Band scale</b>, '
		'<b>Band offset</b> and <b>Unit (UDUNITS)</b>, which apply to every band: a note says when the bands checked '
		'differ in pixel size or in the unit, scale or offset of their records.</p>'
		+ manual('QGIS-plugin#earth-engine-data-by-its-id'),
	'asset_use':
		'<ul><li><b>Images with dates (collection)</b>: a collection of images over time (e.g. the monthly '
		'TerraClimate), aggregated in time like the variables of MonitorEO: maps of a period, time series, trends and '
		'comparisons of periods.</li>'
		'<li><b>Fixed image (image)</b>: an image without dates (e.g. WorldClim, a land cover map), or the mosaic of a '
		'collection of tiles (e.g. a DEM): like the elevation, only its map and its export; the period, the metrics, '
		'the time series and the trends do not apply.</li></ul>'
		'<p><b>Read</b> chooses what its record suggests; an image can only be a fixed image.</p>'
		+ manual('Concepts#earth-engine-data-by-its-id'),
	'band_scale':
		'<p>Many datasets store their values as integers with a factor: the value is the stored one times the '
		'<b>Band scale</b>, plus the <b>Band offset</b> (e.g. 0.0001 for the NDVI of MODIS, 0.1 for temperatures '
		'stored in tenths of a degree). Empty: 1, the values as stored.</p>'
		'<p><b>Read</b> fills it from the record of the Earth Engine data catalog; for other data, read it in the page '
		'of the dataset.</p>'
		+ manual('Concepts#earth-engine-data-by-its-id'),
	'band_offset':
		'<p>What is added to the values after the <b>Band scale</b> (e.g. -273.15 to turn kelvin into degrees Celsius, '
		'with the unit <code>degC</code>). Empty: 0.</p>'
		'<p><b>Read</b> fills it from the record of the Earth Engine data catalog, if it has one.</p>'
		+ manual('Concepts#earth-engine-data-by-its-id'),
	'asset_unit':
		'<p>The unit of the values, after the scale and the offset, written in '
		'<a href="https://docs.unidata.ucar.edu/udunits/current/">UDUNITS</a> (the units of the CF conventions): '
		'<code>mm</code>, <code>degC</code>, <code>K</code>, <code>kg m-2</code>, <code>mm day-1</code>, '
		'<code>W m-2</code>, or <code>1</code> if dimensionless. It goes to the CSV, the README and the GeoTIFF of the '
		'results; empty, they say that no unit was given.</p>'
		'<p><b>Read</b> fills it when the record of the Earth Engine data catalog gives it in a unit that MonitorEO '
		'knows; otherwise the empty field shows what the record says.</p>'
		+ manual('Concepts#earth-engine-data-by-its-id'),
	'where':
		'<p>Only the pixels of the region whose variables pass these conditions (both, if both are checked): e.g. '
		'<b>ELEVATION · Copernicus</b> between 1500 and an empty max keeps the pixels above 1,500 m, <b>SLOPE · '
		'Copernicus</b> with max 20, those with slopes under 20°, and <b>TWI · MERIT Hydro</b> with min 10, the wet '
		'valley bottoms. Give a min, a max or both, in the unit shown. <b>ASPECT · Copernicus</b> is an angle: a min '
		'greater than the max goes across the north, e.g. min 315 and max 45 keeps the slopes that face north.</p>'
		'<p>A variable with dates (NDVI, PRECIP...) is its mean over the <b>Period</b> above, the same pixels for '
		'every step of a series or a trend, and for both periods of a comparison. Series, maps, trends, comparisons '
		'and exports keep only those pixels, and their README says which.</p>'
		'<p>A categorical layer (<b>ECOREGION</b> or <b>BIOME · RESOLVE</b>, theme Ecosystems) has classes, not values: '
		'its condition keeps the pixels of some classes (<b>is one of the classes</b>) or leaves them out (<b>is none '
		'of the classes</b>), given by their codes, e.g. <code>12</code> for the Mediterranean biome (<b>Classes…</b> '
		'lists them). A pixel is kept when the classes kept cover half of it or more.</p>'
		+ manual('Concepts#filtering-the-study-area'),
	'landcover_map':
		'<p>Leaves out of every result (maps, series, trends, comparisons, exports and the burn severity) the pixels '
		'of some land covers, e.g. water bodies or built-up areas, or keeps only those of some, e.g. the forests, after a '
		'land cover map of a year: '
		'<b>ESA WorldCover</b> (10 m, the world, 2020 and 2021), <b>Dynamic World</b> (10 m, the world, the most '
		'frequent class of each year since 2016), <b>CORINE Land Cover</b> (100 m, Europe, 1990 to 2018) or '
		'<b>MODIS MCD12Q1</b> (500 m, the world, every year since 2001). Choose the map of the year closest to the '
		'period of the results. They can take bare dark surfaces (e.g. recent lava) for water, trees '
		'or built-up areas: check them with the NDVI or the true colour.</p>'
		'<p>Each map has its own classes, so the mask takes a few broad land covers, and a table says which classes '
		'of each map are each one (the ⓘ of <b>Land covers</b> lists them for the map chosen). A pixel of a result is '
		'left out (<b>Leave out these land covers</b>) or kept (<b>Keep only these land covers</b>) when they cover, '
		'together, half of it or more; it is always left out where the map has no data (CORINE outside Europe). After a fire or a felling, use a map '
		'from before it: a later one has the burned forest as bare ground. The zones by a land cover map use another '
		'rule: the most frequent land cover of each pixel. Check the box of the group to use it; the README of every result says which land covers it left '
		'out or kept.</p>'
		+ manual('Concepts#land-cover-mask'),
	'landcover':
		'<p>The broad land covers to leave out of the results, or the only ones to keep: water, trees, grassland, wetlands, cropland, '
		'shrubland, built-up, bare ground, and snow and ice.</p>'
		'<p>Under each one, the classes of the map in it, with their codes: checking the broad land cover checks all of '
		'them, and you can check only some. In CORINE, <b>Trees</b> includes the transitional woodland-shrub (324); for the '
		'coniferous forests alone, check only 312.</p>',
	'filters':
		'<p>Removes from each image, before computing, the pixels that its quality bands mark with clouds (and their '
		'shadows), water, snow or many aerosols. Each product has its own bands: aerosols can only be removed in '
		'Landsat 8 and 9 and in the NDVI, EVI and LAI of MODIS.</p>'
		'<p>The filter of what the variable measures is unchecked and greyed out: <b>snow</b> with the NDSI, '
		'<b>water</b> with the NDWI, the Chl-a, the NDCI and the WAVI, and <b>aerosols</b> with the ARSL. The filters you had '
		'come back with another variable.</p>',
	'water_mode':
		'<p>Which water the filter <b>water</b> removes, when it is checked (unchecked: none). <b>Flagged in each '
		'image</b>: the pixels that the quality band of each image marks as water. <b>Permanent water</b>: those '
		'where the JRC Global Surface Water saw water in at least half of the observations of 1984-2021 (Pekel et al. '
		'2016, <a href="https://doi.org/10.1038/nature20584">doi:10.1038/nature20584</a>), the same in every image. The '
		'flags of each image take dark surfaces, such as the ash of a fire, for water: after a fire, use the '
		'permanent water. The flags of MODIS (NDVI, EVI, LSWI, RdNBR, LAI) call shoreline a lot of dry land, so there the '
		'filter also reads how often the JRC saw water. The default is that of each analysis: the flags, and the permanent water in the burn '
		'severity.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'cloud_score':
		'<p>Only for Sentinel-2, and with the check box <b>clouds</b> checked. Checked, clouds are removed with '
		'Google\'s Cloud Score+: a pixel is clear if its score is at least 0.6. Unchecked, with the scene '
		'classification (SCL) of Sentinel-2: shadows, clouds and cirrus.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'snow_ndsi':
		'<p>Only for Sentinel-2 and Landsat, with the filter <b>snow</b> checked. Checked, each image also loses the '
		'pixels whose NDSI (green and shortwave infrared, Hall et al. 1995) is 0.4 or more: the patches and edges of snow '
		'that its quality band (SCL, QA_PIXEL) misses. One image of June with some snow left is enough to raise a '
		'statistic such as the standard deviation or the minimum of an index of moisture (NDMI, LSWI).</p>'
		'<p>Check it in mountains with snow in the season you compute. It is greyed out for the NDSI and the snow cover, '
		'which measure snow, and for the NDWI, the chlorophyll and the WAVI, which measure water: open water has a high '
		'NDSI too.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'view_zenith':
		'<p>Only for the daily surface reflectance of MODIS (MODIS/061/MOD09GA of Terra, MYD09GA of Aqua): its NDWI, '
		'LSWI and cloud frequency (CF); the RdNBR of MODIS of Burn severity takes 40°. Checked, each image '
		'keeps only the pixels seen at a view zenith angle of at most so many degrees (40 by default; band SensorZenith): '
		'far from the nadir, a pixel of MODIS is larger (up to about 2 x 4.8 km at the edge of the swath) and looks '
		'through more atmosphere. Unchecked, every pixel of the swath. The 8-day NDWI and LSWI (MOD09A1) already keep '
		'the observation of low view angle of each pixel.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'harmonize':
		'<p>Only for the variables of Landsat computed from its reflectance (not the land surface temperature, the snow '
		'or cloud frequency, nor the NDWI and the NDSI: the functions were fitted on land without water or snow). '
		'Checked (by default), the surface reflectance of Landsat 5 and 7 is turned into that of Landsat 8 and 9 with the '
		'functions that MonitorEO fitted on Landsat Collection 2, one for Landsat 5 (TM) and one for Landsat 7 (ETM+): '
		'their sensors see '
		'the same surface with other values (the NDVI of Landsat 8 is higher), a step in 2013 that a trend of a long '
		'series takes for a change.</p>'
		'<p>Uncheck it to use the reflectance of each sensor as it is.</p>'
		'<p>A result whose values come from Landsat 5 or 7 and from Landsat 8 or 9 without it (unchecked, or a variable '
		'that cannot have it, as the snow), in a period with images of both (e.g. across 2013) or in the two periods of '
		'a comparison, warns that part of the change may come from the change of sensor (not the counts of images).</p>'
		+ manual('Concepts#per-pixel-filters'),
	'landsat7':
		'<p>Only for Landsat. Landsat 7 is used until 2003-05-31, when the scan line corrector of its sensor failed; '
		'after it, each image has stripes without data (about 22 % of the scene). Checked, its images after that day are '
		'used too: more images in cloudy places, and images between Landsat 5 (until 2012-05-05) and Landsat 8 (from '
		'2013-03-18), a period that has no data without them. With <b>Only in the gap between Landsat 5 and 8</b> also '
		'checked, only its images of 2011-11-18 to 2013-03-17: the series of other years keep Landsat 5, 8 and 9 alone. '
		'With <b>Only in the steps with few images</b>, only in the steps (years, months...) that Landsat 5, 8 and 9 see on '
		'less than 80 % of the region, or on few of their days, whatever the year (for the LST, until 2019, as it passes earlier since then). '
		'The results warn of the stripes; the reflectance of Landsat 7 (ETM+) is not that of Landsat 8 and 9 (OLI): Roy '
		'et al. 2016.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'min_coverage':
		'<p>A step (a month, a year...) with clouds, snow or few images over the region has the value of the few pixels '
		'left, which can be far from that of the region. <b>As each analysis</b>, the default: the anomalies, the trend '
		'table, the comparison of periods and the recovery leave out the steps with data on less than 80 % of what the '
		'best step sees, with a warning that names them and their coverage; the time series keeps them, with the warning. '
		'<b>50%</b> or <b>80% of the region</b>: no value in the steps with valid pixels in less than that part of all '
		'its pixels, also in the series and its export. <b>Keep every step</b>: none is left out. The table always has the '
		'coverage of each step, and the chart draws hollow the points under half of the region and those '
		'of the steps that the warning names. A year or a season whose images take less than half of the days of the best '
		'one (e.g. a summer seen only on two days of June) keeps its value in every analysis, with a hollow point and a '
		'warning with its dates: it may look like a change.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'tide':
		'<p>For salt marshes and tidal flats, in the time series (step Annual) and the trend table (Year), with the metric mean of a '
		'variable of Sentinel-2 or Landsat. These satellites pass at about the same hour, so the tide of their images goes round every 14.8 '
		'days, and the mean of a year depends on the tides that its clear images caught. Checked, that cycle is fitted to the '
		'daily values of all the years and taken out of them before the mean of each year. It is only done where the cycle also '
		'predicts images left out of the fit, with at least 30 images: a warning says where not, and why. It needs no tide data.</p>'
		+ manual('Concepts#tides'),
	'common_pixels':
		'<p>For the anomalies, the trend table, the comparison of periods and the recovery. Checked, each pixel is taken '
		'minus its own mean of the reference (in the trends, of all the years) before the region is averaged, and the mean '
		'of the region is added back: a step that sees only part of the region is compared with that same part, not with '
		'the whole. It corrects which pixels are seen, not the few images of the step. Only with the statistic mean, and '
		'not with daily steps.</p>'
		+ manual('Concepts#per-pixel-filters'),
	'topographic':
		'<p>Only for Landsat. Checked, the reflectance of each image is corrected for the relief before the variable is '
		'computed (SCS+C, Soenen et al. 2005, with the slope and aspect of the SRTM and the position of the sun of the '
		'image): in mountains, the slopes facing the sun look brighter, and those facing away darker, than the same '
		'cover on flat ground. Sentinel-2 does not need it: its images come already corrected for the relief.</p>'
		'<p>Check it in mountains (slopes of more than 5°) to compare north and south faces, or dates with a low sun '
		'(winter). Leave it unchecked on flat land (it changes nothing), for water and snow, and when you only follow '
		'the same place in the same season. It takes longer in Earth Engine.</p>'
		+ manual('Concepts#topographic-correction'),
	'step':
		'<p>How often the series gives a value: <b>Monthly</b>, <b>Annual</b>, <b>16 days</b> (blocks of 16 days from '
		'January 1 of each year) or <b>Daily</b> (each day with images). Long steps take less time and have fewer gaps '
		'because of clouds.</p><p>To compare periods: monthly, 16 days or annual.</p>'
		'<p>The <b>snow cover days</b> (SCD) are drawn with a bar per step, over their table: with Annual and a season, '
		'the days of each season; with Daily, a bar per day with images, the share of its clear pixels with snow (0 to '
		'1 day).</p>'
		'<p>The <b>snow melt-out day</b> (SMOD) has one value per year (or season of each year), and the primary '
		'production (GPP, NPP) one image per year: their step is always <b>Annual</b>.</p>'
		+ manual('Concepts#from-the-pile-of-images-to-a-number-metric-and-statistic'),
	'ts_metric':
		'<p>How the images of each step are summarized on each pixel: with the step Monthly and <b>Mean</b>, the mean '
		'of the images of each month. The median and the percentiles resist outliers better, such as clouds that '
		'escape the filters.</p><p><b>Sum</b>, only for the evapotranspiration, the precipitation and the water balance, '
		'is the total of each step: with the step Annual, that of each year.</p>' + SPREAD_HELP
		+ manual('Concepts#from-the-pile-of-images-to-a-number-metric-and-statistic'),
	'stat':
		'<p>How the pixels of the region (of each polygon) are summarized in one value per step, after the metric of '
		'each step: their mean, median, minimum, maximum or a percentile, or how different they are from each other, '
		'the <b>Standard deviation</b> (in the unit of the variable) or the <b>Coefficient of variation</b> (100 × '
		'standard deviation / mean, in %, to compare regions or variables with different means).</p>'
		'<p>It is also the statistic of the <b>Trend table of the region</b> and of the comparison of periods.</p>'
		+ manual('Concepts#from-the-pile-of-images-to-a-number-metric-and-statistic'),
	'doy':
		'<p>Checked, with a step shorter than a year, the chart of the series is drawn over the days of the year, from '
		'January to December. With <b>Between years</b> <b>A line per year</b>: a line for each year, from the oldest '
		'(light) to the newest (dark and thicker), to compare the years: when the snow comes and goes, how green each '
		'spring is. Each line is a calendar year, so a season that crosses the new year (the snow of October to May) is '
		'split between two lines.</p>'
		'<p>With a metric in <b>Between years</b> or a variable in <b>Right axis</b>: the <b>seasonal profile</b>, a line '
		'per variable (see their help).</p>'
		+ manual('Concepts#a-line-per-year-over-the-days-of-the-year'),
	'doy_interannual':
		'<p>Only with <b>Chart</b> checked. <b>A line per year</b>: a line for each year. A metric: the <b>seasonal '
		'profile</b>, a line per variable: for each step of the year (each month with the step Monthly, each 16-day '
		'period from January 1 or from the first day of the season, each calendar day with the step Daily), that metric '
		'of its values in the years of the period, e.g. the <b>Median</b> of the NDVI of each month of 2018-2024, drawn '
		'at the median day of the year of the step. <b>Percentile 25</b> and <b>Percentile 75</b> bound the usual '
		'years. The <b>Standard deviation</b> (of a sample, n - 1) and the <b>Coefficient of variation</b> (100 × '
		'standard deviation / mean, in %) between the years show how much each step of the year changes from one year '
		'to another; they need two years with values.</p>'
		'<p>The window, its table and its CSV have the profile: a row per region, variable and step of the year, with '
		'its value, its day of the year and the number of years with a value (Years).</p>'
		+ manual('QGIS-plugin#5-compute-the-time-series'),
	'doy_other':
		'<p>Only with <b>Chart</b> checked: a second variable of the catalog, on a <b>right axis</b> (red), with the '
		'variable of the panel on the left axis (blue), e.g. the NDSI and the NDVI of Sentinel-2: when the snow melts '
		'and the vegetation greens. It is computed as the first one: the same region, period, season, step, metric of '
		'each step, statistic of the region, pixel filters and pixels (<b>Only the pixels where</b> and the land cover '
		'mask), with its own rules (the snow and cloud cover frequencies, SCF and CF, only take the metric Mean, and the '
		'snow cover days, SCD, the metric Days, and the snow melt-out day, SMOD, the metric Melt-out day). Each '
		'variable takes the filters you chose, without that of what it measures: with the NDSI and the NDVI, the NDSI '
		'keeps its snow and the NDVI is computed without it, on either axis. With the SCF or the CF in the panel, whose '
		'filters are fixed (greyed out), the filters checked before choosing them. When '
		'MODIS has two collections (Terra and Aqua), the first one of the catalog, named in the tip of each item. With a '
		'variable here, <b>Between years</b> is a metric (the Median, if it was A line per year).</p>'
		'<p>Each y axis goes from the minimum to the maximum of the values of its own variable, so that both lines fill '
		'the chart, whatever their units.</p>'
		+ manual('QGIS-plugin#5-compute-the-time-series'),
	'series_list':
		'<p>Time series, trend tables, comparisons and burn severities computed in this QGIS session. Choose one and '
		'press <b>Show</b> to open its window again, with its chart (if it has one), its table and the buttons to save '
		'them: <b>Save CSV…</b>, <b>Save chart…</b> and, for a burn severity, <b>Save GeoTIFF…</b> (and <b>Save '
		'perimeter…</b>, the polygons of the burned area).</p>'
		'<p>In the window of a time series, <b>Map of</b> and <b>Add to the map</b> add the map of its whole period or '
		'of one of its dates, with its days in the Temporal Controller. If the images of the variable have a true '
		'colour (Sentinel-2, Landsat and the cloud frequency of MODIS), <b>Layer</b> chooses the <b>Index</b>, its '
		'<b>True colour (RGB)</b>, the red, green and blue reflectance of the same images and pixels, or <b>Both</b>, '
		'the true colour under the index. The true colours of a series are stretched as its first one, so that its '
		'dates can be compared.</p>'
		'<p>Each window also shows the <b>parameters</b> of its analysis, with <b>Copy parameters</b> and <b>Save '
		'parameters…</b>; saving its CSV or GeoTIFF writes them next to it (<code>name.parameters.json</code>).</p>'
		'<p>The list is lost when QGIS is closed: save what you want to keep.</p>'
		+ manual('QGIS-plugin#5-compute-the-time-series'),
	'parameters':
		'<p>The <b>parameters of an analysis</b> are a small JSON file: the version of MonitorEO, the analysis (the '
		'function of MonitorEO that computes it) and its parameters, with the same names as in Python, R, the command '
		'line, the MCP server and the Earth Engine app, e.g.</p>'
		'<p><code>{"monitoreo": "0.3.52", "analysis": "time_series", "parameters": {"region": {"wdpa_id": 555588816}, '
		'"variable": "NDVI", "sensor": "Landsat", "start": "2023-01-01", "end": "2025-12-31", "step": "monthly", '
		'"metric": "mean", "stat": "mean"}}</code></p>'
		'<p>With them an analysis can be repeated, changed (another period, another region) or taken to another '
		'tool. The files of the results are not in them: each tool writes its own.</p><ul>'
		'<li><b>Parameters</b>, beside the button of each analysis: <b>Copy parameters</b> or <b>Save parameters…</b> '
		'of the analysis as that button computes it, from the fields of the panel (with <b>Compare with</b>, the '
		'comparison of the periods).</li>'
		'<li><b>Apply parameters</b>: <b>Paste parameters</b> (copied here or in another tool) or <b>Open '
		'parameters…</b> (a <code>.json</code> file, also those that every result writes next to its files, '
		'<code>name.parameters.json</code>) fill the fields of the panel (region, variable or Earth Engine data, '
		'period, season, pixel filters, conditions, options of the analysis) and bring its group into view. They '
		'compute nothing: press the button of the analysis.</li>'
		'<li>The window of each result shows its parameters, and copies or saves them.</li></ul>'
		'<p>What cannot be applied is <b>not applied</b>, and a message lists it with the reason: a parameter that the '
		'analysis does not have in this version of MonitorEO, a variable or sensor that is not in its catalog, or a '
		'value that the panel has no field for (a region it does not take, such as an ecoregion by its code; an option '
		'of Python or R that the panel does not have; a value that its lists do not have). If it is the region, the panel is '
		'left without one and the analyses ask for it: they never compute over the one that was there before. A region drawn in a layer '
		'chooses the layer of <b>Region → Layer</b> (or an earlier <i>Region of the parameters</i>) if it gives the '
		'same polygons, or else comes back as a temporary layer, <i>Region of the parameters</i>; the protected areas or '
		'administrative units, by their ID (<b>Search</b> gives their names); the map extent and the points at its center, by '
		'zooming the map, which keeps the shape of its window.</p>'
		+ manual('QGIS-plugin#parameters-of-an-analysis'),
	'trend_step':
		'<p>Parts of the year whose trend is computed over the years of the period: <b>Year</b> (the whole year, or '
		'the season if it is checked), <b>Months</b> (each of the 12) or <b>16 days</b> (23 blocks from January 1). '
		'Each year gives a value of each part; with those values, the Mann-Kendall test tells whether there is a trend, '
		'and Sen\'s slope, how much the variable changes per year.</p>'
		'<p>At least 2 years are needed, and better 8 or more: for long series, Landsat or MODIS.</p>'
		+ cite_html(method_references('trends')) + manual('Concepts#seasonal-trends-mann-kendall-and-sen'),
	'trend_metric':
		'<p>How the images of each part of the year are summarized in each year: with <b>Months</b> and <b>Mean</b>, '
		'the mean of the images of each July. In the table, that value is computed for the region with the '
		'<b>Statistic of the region</b> of the group Time series; in the map, on each pixel.</p>'
		'<p>With <b>Year</b> and the mean or the median of a satellite variable, the table also computes the trend with the other of '
		'the two (<b>Other metric</b>), and a warning says if its sign or its significance changes. Do not choose the metric by its '
		'p-value: decide it before, and give the other one as a check.</p>'
		+ manual('Concepts#does-the-trend-depend-on-the-metric-of-each-year'),
	'trend_test':
		'<p>The test of the trend of each part of the year: <b>Mann-Kendall</b>, or a version of it corrected for '
		'the autocorrelation of the yearly values. Values that depend on those of the years before (a slow recovery '
		'of the vegetation after a fire, several dry years in a row) make the Mann-Kendall test find significant '
		'trends too often.</p><ul>'
		'<li><b>MK-AR1</b>: the test for years that depend on the one before: its Z divided by the square root of n/n*, '
		'computed from φ, how much a year depends on the one before (0: nothing). The table gives its p and φ with every '
		'test, and a warning when a significant trend is not so with it. It misses more real trends, and an abrupt change '
		'(a fire) looks to it as dependent years; on the map it takes 4 to 8 times as long.</li>'
		'<li><b>Hamed-Rao</b>: the variance of the test multiplied by n/n*, from the significant autocorrelations of '
		'the ranks of the values without their trend (the table gives n/n*; 1, not corrected).</li>'
		'<li><b>TFPW</b> (trend-free pre-whitening): the test on the values without their lag-1 autocorrelation (r1 in '
		'the table), after removing their trend and adding it back; one year less.</li></ul>'
		'<p>With the few years of the satellites, Hamed-Rao and TFPW find more false trends than Mann-Kendall: in simulated '
		'series of 26 years with φ 0.3, 16 and 14 % instead of 5 % (Mann-Kendall 13 %, MK-AR1 6 %).</p>'
		'<p>Sen\'s slope is the same with every test. A correction needs 3 years or more with data (MK-AR1, 8), and with few '
		'years the autocorrelation is poorly estimated: better 10 years or more.</p>'
		'<p>With 20 years with data or more, and with every test, the table also says whether the <b>slope changes</b> within the '
		'period, e.g. a rise that stopped years ago: the p of that change, the year when it happened (approximate), and Sen\'s slope and '
		'its p until then and since then. A warning says it in words, and the chart draws both lines. A stop in the last years '
		'of the period is often missed, and an abrupt step near the start or the end can pass for a change of slope: the table gives its year (Or a step in) when it fits '
		'at least as well. Look at the yearly values too.</p>'
		+ cite_html(method_references('trends_mk-ar1') + method_references('trends_tfpw') + method_references('trends_change'))
		+ manual('Concepts#seasonal-trends-mann-kendall-and-sen'),
	'trend_part':
		'<p>The part of the year that the <b>Trend map</b> paints: a month or a block of 16 days (with <b>Year</b>, '
		'the whole year).</p>'
		'<p>The map has six bands per pixel: Sen\'s slope (the one painted, from red, decrease, to green, increase; '
		'for a temperature, from blue, cooler, to red, warmer), '
		'Kendall\'s τ, Z, p-value, intercept (the value of the line in the first year) and number of years with data. '
		'Query them with <b>Identify Features</b>.</p>'
		+ manual('QGIS-plugin#6-trends'),
	'trend_colours':
		COLOUR_RANGE.replace('the colour ramp is spread', 'the colours of Sen\'s slope are spread') +
		'<p>The slope is painted symmetric around 0 (no change, the colour in the middle), up to the largest of its two '
		'percentiles in absolute value. The same range for the maps of the trend table (<b>Add to the map</b> of its '
		'window).</p>' + manual('QGIS-plugin#6-trends'),
	'trend_alpha':
		'<p>Checked, the trend map only shows the pixels with a significant trend (p-value &lt; 0.05); the others are '
		'left with no data. Unchecked, it shows all of them.</p>'
		'<p>A high p-value does not prove that there is no change: with few years or much variability, the test has no '
		'power to see it.</p>' + manual('Concepts#seasonal-trends-mann-kendall-and-sen'),
	'trend_fdr':
		'<p>For the trend map and for the <b>Trend of the variable</b> of <b>Area by class</b>. '
		'Instead of p &lt; 0.05: only the pixels significant at the <b>false discovery rate</b> q of the procedure of '
		'Benjamini &amp; Hochberg (1995) over all the pixels of the region. With p &lt; 0.05, about 5 % of the pixels '
		'without a trend come out significant, and a map has thousands of them; with the FDR, at most a share q of the '
		'significant pixels is expected to be false. Earth Engine first computes the threshold p* from a histogram of the '
		'p-values of the region (the name of the layer says it, with the pixels that pass).</p>'
		'<p>The values of neighbouring pixels are correlated: the procedure stays valid or a bit conservative, and '
		'Wilks (2016) recommends q = 2 alpha, e.g. 0.1.</p>' + manual('Concepts#false-discovery-rate-of-the-trend-maps'),
	'area_kind':
		'<p><b>Compute the areas</b> gives the <b>hectares</b> and the <b>%</b> of each class over each feature of the '
		'region, in a window with its chart and table (CSV with its README):</p><ul>'
		'<li><b>Land cover map</b>: the classes of a land cover map of a year (ESA WorldCover, Dynamic World, CORINE '
		'Land Cover, MODIS), each with its broad land cover. No variable, nor <b>Land cover mask</b> or <b>Only the '
		'pixels where</b> (they are for the classes of a variable: uncheck them). With <b>changes to</b> another year, '
		'its changes: the hectares of each pair of classes (from the first year to the other) and a Sankey diagram of '
		'the broad land covers (of the first feature of the region, named in its title, when it has several). The maps '
		'can take bare dark surfaces (e.g. recent lava) for water, trees or built-up areas: check the '
		'changes with the NDVI or the true colour of the same dates.</li>'
		'<li><b>Classes of the variable</b>: its map (with the options of the group <b>Map</b>) cut at the '
		'<b>Breaks</b>, e.g. <code>1500, 2000, 2500</code> for the elevation bands (below 1500, 1500 to 2000, ...). '
		'<b>A table of</b> each year, month or 16 days gives them through time, e.g. the hectares of open water of a reservoir '
		'each September: NDWI, break 0, each year, and the <b>Season</b> from 09-01 to 09-30. Turbid or very shallow water and '
		'flooded crops can stay below 0: for the paddies, the LSWI in the weeks of the flooding, without the water filter, '
		'together with the NDVI (see the manual). Each step is then the metric of its '
		'images (without the temporal aggregation of the group Map), with a chart over time; the steps that see less of '
		'the region than the others (clouds), or that are not whole, are marked: do not compare their hectares.</li>'
		'<li><b>Trend of the variable</b>: its trend on each pixel (with the options of the group <b>Trends</b>) in '
		'significant decrease, no significant trend and significant increase (p &lt; 0.05 of its <b>Test</b> or, with the '
		'false discovery rate of <b>Trends</b> checked, that rate). The window says how many hectares chance alone would give: '
		'if no pixel had a trend, some 5 % of them would still have p &lt; 0.05, half in each direction.</li>'
		'<li><b>Classes of a categorical layer</b>: with <b>ECOREGION</b> or <b>BIOME · RESOLVE</b> as the variable '
		'(theme Ecosystems), its own classes with area in the region, with their colours: the ecoregions with their '
		'biome, or the biomes.</li></ul>'
		'<p>The area of each pixel is its true area; the % is of the area with a class.</p>'
		+ manual('Concepts#area-by-class'),
	'ring':
		'<p>Checked, the time series has three lines: that of the region (the affected area: a burnt area, a plot), that '
		'of its <b>control ring</b>, the land around it from <b>gap</b> metres off its edge to <b>gap + width</b> '
		'metres, with its pixels matched to those of the region by strata of elevation (100 m) and aspect (8 sectors of 45°): '
		'the pixels of the ring of each stratum are kept at random in the share of that stratum in the region (and in '
		'the land covers of the conditions), and their <b>difference</b> (region − ring). The ring shares the weather of the region, so '
		'the difference keeps what happened to the region alone (BACI: before-after control-impact). Also the control '
		'of the <b>Recovery after a disturbance</b>. Not with the comparison of periods or a line per year.</p>'
		'<p>With coarse data (MODIS, 500 m) a narrow ring keeps a handful of pixels: below 30 the result warns and '
		'proposes a wider ring, tried in Earth Engine; without any pixel it stops. With a gap smaller than the pixel, the '
		'pixels of the edge mix burnt and unburnt land.</p>'
		+ manual('Concepts#the-control-ring'),
	'ring_exclude':
		'<p>Another fire inside the ring is not a control: it lowers the ring and hides part of the change of the region. With '
		'a burnt area of EFFIS as the region, the result warns of the other fires of EFFIS of the period in the ring, with '
		'their IDs. Write here:</p>'
		'<ul><li><b>effis</b>: leaves out all of them, and the result says which;</li>'
		'<li>the <b>IDs</b> of burnt areas of EFFIS, with commas: <code>203085, 50364</code>;</li>'
		'<li>a region in JSON, e.g. <code>{"file": "/path/fires.gpkg"}</code>.</li></ul>'
		'<p>EFFIS lacks some small fires, and starts in 2000: check other sources (e.g. the regional '
		'administration) if the control falls with the fire.</p>'
		+ manual('Concepts#the-control-ring'),
	'anomaly_reference':
		'<p>The z of each step (of the step, metric and statistic of <b>Time series</b>) is its value minus the mean '
		'of the same part of the year (that month, those 16 days; the year, in an annual series) in the years of this '
		'<b>reference period</b>, divided by their standard deviation: how many usual deviations between years it is '
		'above (z &gt; 0) or below (z &lt; 0) the usual value of that time of the year. Each part of the year needs at '
		'least 3 years with a value in the reference. Write two dates or two years (2001 to 2020 is from 1 January 2001 to '
		'31 December 2020). Empty: the whole period. A reference that begins before the period '
		'makes the series start with it; it cannot end after the period.'
		'</p>' + manual('Concepts#standardized-anomalies'),
	'anomaly_threshold':
		'<p>An <b>episode</b> is a run of consecutive steps with z at or beyond this threshold of the same sign (at '
		'most −threshold: a drought, a defoliation; at least the threshold: an unusually green or wet spell), with its '
		'first and last step, its number of steps, its peak (the most extreme z), its intensity (the sum of its z) and '
		'its mean z. 1.5 by default; 2 for rarer events.</p>' + manual('Concepts#standardized-anomalies'),
	'recovery_event':
		'<p>The date of the disturbance (a fire, a frost, an avalanche...), inside the period, with at least the years '
		'of the reference before it (with an annual step, as many whole calendar years or, with a season, complete seasons). The time series of the region (the '
		'metric and statistic of <b>Time series</b>) '
		'gives the metrics of Marcos et al. (2023): the reference (median ± MAD of the years before), the impact, and '
		'the years to the inflection point (DIT), back to the reference interval (RRT) and to the equilibrium (RET: '
		'the relative change of the yearly medians below <b>Equilibrium</b>). With <b>Control ring</b> (Time series), '
		'also those of the ring and of the difference region − ring, which removes the weather of the years. A season '
		'only with the annual step.</p>' + manual('Concepts#recovery-after-a-disturbance'),
	'recovery_direction':
		'<p>The direction of the change caused by the disturbance, when it is known: <b>Decrease</b> for the NDVI after '
		'a fire or a frost. By default, that of the median of the first year after the event, which a few extreme '
		'steps can turn (a winter with snow, with few clear images). It decides which extreme is the impact (percentile '
		'5 in a decrease, 95 in an increase), the sign of the minimum effect and the inflection of the trend, for every series. '
		'The notes say when the median of the first year goes the other way.</p>'
		+ manual('Concepts#recovery-after-a-disturbance'),
	'recovery_affected':
		'<p>A control area of its own, instead of the <b>Control ring</b>: the names of two features of the layer of '
		'the region (<b>Region → Layer</b>, in its field of names), the affected one and the control (unburned land '
		'near it, of the same vegetation, e.g. drawn by hand and matched by elevation and aspect). Then the series and '
		'metrics of both and of their difference affected − control (BACI) are computed, as in the other tools with '
		'<code>affected</code> and <code>control</code>. Empty both for the region as one area.</p>'
		+ manual('Concepts#recovery-after-a-disturbance'),
	'change_metric':
		'<p>The value of each year: this metric of its images (within <b>Season</b> of the tab Data, e.g. 1 July '
		'to 31 August, which avoids comparing springs with autumns). LandTrendr fits straight segments to those '
		'values on each pixel; a <b>change</b> is one segment, and starts the year after its first vertex. It '
		'needs 6 years with a value at least, and better 20 or more.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_direction':
		'<p><b>Decrease</b>: a loss of the variable, as the NDVI after a fire, a felling or a dieback. '
		'<b>Increase</b>: a gain, as the regrowth or an encroachment (or the disturbances of a variable that rises '
		'with them, as the land surface temperature).</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_min':
		'<p>The smallest change to keep, a positive number in the unit of the variable (e.g. 0.1 of NDVI). Every '
		'pixel has a change, also an undisturbed one (its noise): choose it from an area without disturbances. It '
		'matters most with <b>The fastest</b>, <b>The newest</b> or a limit of years, which without it may choose '
		'that noise.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_sort':
		'<p>Of the changes of a pixel that pass the filters: <b>The greatest</b>; <b>The fastest</b>, the shortest '
		'and, of those, the greatest; or <b>The newest</b>, the last one. A slow and long decline can be greater '
		'than an abrupt fall of the same pixel and hide it: then use <b>The fastest</b>, or a limit of years.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_duration':
		'<p>Only the changes that last at most these years. 3 keeps the abrupt ones (a fire, a felling, a '
		'windthrow) and leaves out the gradual ones (a dieback, a drought of several years). A change that starts or ends '
		'in a gap of the images counts with the shortest duration that it can have.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_years':
		'<p>Only the changes that start in these years, both included, e.g. 2012 and 2016 for a drought or a pest '
		'known to be of those years. Empty: any year of the period. LandTrendr is fitted to the whole period all '
		'the same. A pixel without images in some years can have started its change in any of them (2011-2013): it '
		'is kept if one of them is in these years.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_segments':
		'<p>The most straight segments that the model of a pixel can have (6, as Kennedy et al. 2018). More '
		'segments follow more changes, and also more noise.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_recovery':
		'<p>LandTrendr refuses a model with a recovery faster than 1 / this number of years: 0.25, 4 years at '
		'least. Where the vegetation comes back sooner (a shrubland after a fire), 1 accepts a recovery of one '
		'year; otherwise the pixel keeps a straight line, without a change, or its fire looks like a slow and small decline '
		'of many years.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'change_pval':
		'<p>A model with vertices is kept if the p-value of its F test is this one at most (0.05). With few years, '
		'0.1 keeps more changes, and more false ones.</p>' + manual('Concepts#the-greatest-change-of-each-pixel-landtrendr'),
	'trend_deseasonalize':
		'<p>Only with the parts of the year <b>Year</b>. Checked, the value of each year is not that of all its images '
		'together but the mean of the months of the climatology plus the mean anomaly of its months: every month '
		'weighs the same, so the months with more clear images (the summer, for the land surface temperature) do not '
		'weigh more, and a missing month does not move the year by its usual value. A year needs half of the months '
		'with a value. For the trend table and the trend map.</p>' + manual('Concepts#seasonal-trends-mann-kendall-and-sen'),
	'trend_zones':
		'<p>For «does the trend depend on the elevation, or on the land cover?». Checked, <b>Trend table of the region</b> '
		'gives the trend of each zone of <b>Gradients → Bands of</b> (the elevation bands cut at its values, the classes of '
		'ECOREGION or BIOME, or the land covers of a map) and, under it, <b>the trend of the yearly difference between each '
		'pair of zones</b>, which is what answers the question: the trends of two zones differ only if that one is '
		'significant (its p-value corrected for the number of pairs, Holm 1979).</p>'
		'<p>A significant trend in one zone and not in another is <b>not</b> evidence that they differ (Gelman &amp; Stern '
		'2006): with the same trend in every band it happens often, by chance. Nor does a difference that is not '
		'significant prove that they are equal. The trend map is the same with or without it.</p>'
		'<p>The table has the area of each zone. A zone under 1 % of that area or under 30 pixels of the map of the zones '
		'is in the table but not in the pairs: each pair more makes the correction of the others stricter.</p>'
		'<p>With an area of two to four polygons (a place and its control) and no zones, the same test is made between '
		'them, under the table.</p>'
		+ manual('Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation'),
	'trend_min_years':
		'<p>The years with data that each pixel of the trend map needs: those with fewer are left out, and a warning says '
		'how many. The slope of 2 or 3 years is mostly their noise, and a few such pixels (a coast, an island) stretch the '
		'colours of the whole map and hide the pattern of the others. <b>Automatic</b>: 8 years, from which the test of '
		'Mann-Kendall works well enough, or half of the years of the period if they are fewer than 16 (at least 3). Also '
		'for the classes of the trend of <b>Area by class</b>.</p>' + manual('Concepts#seasonal-trends-mann-kendall-and-sen'),
	'map_z':
		'<p>Only with <b>Compare with</b>. Checked, the map is the difference between the periods in <b>standardized '
		'anomalies</b>: the mean of the other period minus that of the reference, divided by the standard deviation '
		'between the years of the reference (by years of each period). A z of −2: two usual deviations below; it '
		'compares places with more or less variation from year to year.</p>' + manual('Concepts#comparison-of-two-periods'),
	'map_detrend':
		'<p>Only with <b>Standardized</b>, and a reference of at least 4 years. Checked, the linear trend of the years '
		'of the reference is taken out: the other period is compared with the prediction of their least-squares line '
		'for its mean year, in units of the residual standard deviation around the line, so that a steady greening or '
		'browning that goes on is not read as a change. The p-value is that of the prediction (n − 2 degrees of '
		'freedom; Draper &amp; Smith 1998): it grows with the distance to the other period, since the line is '
		'extrapolated. Unchecked (by default), the mean of the reference years.</p>' + manual('Concepts#comparison-of-two-periods'),
	'map_fdr':
		'<p>Only with <b>Standardized</b>. Checked, the map shows only the pixels whose other period differs from the '
		'years of the reference at the <b>false discovery rate</b> q of Benjamini &amp; Hochberg (1995) over all the '
		'pixels: the p-value of each pixel is that of Student\'s t of the difference of the means of the years (n − 1 '
		'degrees of freedom, n the reference years with a value). Among many pixels, some differ by chance; with the '
		'FDR, at most a share q of those shown is expected to be false. The name of the layer says the threshold p* and '
		'the pixels that pass.</p>' + manual('Concepts#comparison-of-two-periods'),
	'zones':
		'<p>Unchecked, <b>Statistics of the region or each band</b> gives the mean, standard deviation, coefficient of '
		'variation, minimum, percentiles 5, 50 and 95 and maximum of the map of the variable over each feature of the '
		'region. Checked, <b>by bands</b>: the percentiles 25, 50 and 75 and the mean of the map of the variable (with '
		'the options of the group <b>Map</b>) in each band of the elevation (or of the slope, of the topographic '
		'wetness index, or of a variable of WorldClim) cut at the values written, e.g. <code>1500, 2000, 2500</code>: '
		'below 1500 m, 1500 to 2000 m, ... '
		'They show how the variable changes with the altitude, e.g. the snow or the greenness from the valley to the '
		'summits.</p>'
		'<p>With a categorical layer (<b>ECOREGION</b> or <b>BIOME · RESOLVE</b>), each of its classes in the region is '
		'a zone, without breaks: the variable in each ecoregion or biome. A categorical layer as the variable gives the '
		'majority class of each zone.</p>'
		'<p>With a <b>land cover map</b> and its year (e.g. CORINE Land Cover 2018), each broad land cover in the region '
		'is a zone: water, trees, cropland, built-up... e.g. the temperature of a city and of the cropland around it. On '
		'pixels more than twice as big as those of the map (1 km for the temperature of MODIS), each pixel is of its most '
		'frequent land cover, so it may mix several; the <b>Land cover mask</b> uses another rule, half of the pixel or '
		'more, so their pixels are not the same.</p>' + manual('Concepts#gradients-elevation-bands-and-profiles'),
	'transect':
		'<p><b>Profile along the line</b>: the map of the variable (with the options of the group <b>Map</b>) and the '
		'elevation along a line of a layer of lines (the selected one, or its first one), cut in 100 segments (at least '
		'a pixel of the data long, so fewer on lines shorter than 100 pixels): the mean of the pixels that each segment '
		'crosses. Draw it in a new temporary layer of lines, from the valley to the summit, across a fire or along a '
		'river.</p><p>Not for a categorical layer (ECOREGION, BIOME), whose values are class codes.</p>'
		+ manual('Concepts#gradients-elevation-bands-and-profiles'),
	'catalog_search':
		'<p>Searches the <b>Earth Engine data catalog</b> by words in English (in the title, ID, keywords or description '
		'of each dataset: at least half of them): the collections of images with data in the <b>Period</b> and the '
		'images, fixed layers without dates (a DEM, the climate of WorldClim), whatever their dates; when the region is '
		'the map view, over it. The copy of its index in MonitorEO is searched, without Earth Engine. Choose a dataset in '
		'<b>Dataset</b>: its ID goes to <b>Earth Engine ID</b> and it is read (its bands, units and how to cite it).</p>'
		+ manual('Concepts#earth-engine-data-by-its-id'),
	'anim_step':
		'<p>The <b>animation</b> (a timelapse) has a frame per year, month, 16 days or day with images of the period '
		'(within the <b>Season</b>, if there is one), with its date written on it, the title, the colour ramp with its '
		'unit and the credits of the data. By default each frame has its own colours (from its percentiles 1 and 99: '
		'see <b>Colour range</b>), written on it; with <b>Same colours in every frame</b>, one colour ramp for all of '
		'them, so that they can be compared. The pixels without data in a step are light grey.</p>'
		'<p>At most 120 frames: for long periods, a frame per year. Earth Engine makes each frame, so it takes some '
		'minutes. The window plays the GIF, with the date and the number of images of each frame, and saves it with '
		'its README.</p>' + manual('QGIS-plugin#12-animation-timelapse'),
	'anim_metric':
		'<p>How the images of each frame are joined on each pixel: the median (by default), the mean, the minimum, the '
		'maximum, a percentile, the standard deviation or the coefficient of variation (%).</p>'
		+ manual('Concepts#from-the-pile-of-images-to-a-number-metric-and-statistic'),
	'anim_fps':
		'<p>Frames per second of the GIF: 1 (by default) shows each year for a second, 0.5 for two seconds.</p>'
		+ manual('QGIS-plugin#12-animation-timelapse'),
	'anim_colours':
		COLOUR_RANGE.replace('each map with its own', 'each frame with its own (the window shows the range of each '
		                     'frame)') + manual('QGIS-plugin#12-animation-timelapse'),
	'anim_same':
		'<p>Checked, every frame has the same colours, so that they can be compared: from the lowest '
		'to the highest of the percentiles of the <b>Colour range</b> (by default 1 and 99) of all the frames, or from '
		'its <b>min</b> to its <b>max</b>. If the clouds left few pixels in a frame, it can widen the range: write the '
		'<b>min</b> and the <b>max</b>. It is checked by default. Unchecked, each frame is stretched between its own percentiles, which shows the patterns of each date better '
		'but not the changes between them. With both <b>min</b> and <b>max</b> written, always the same colours.</p>'
		+ manual('QGIS-plugin#12-animation-timelapse'),
	'map_metric':
		'<p>How the images of the period (or of each year or month, according to the <b>Temporal aggregation</b>) are '
		'summarized on each pixel. The <b>Median</b> resists outliers better than the mean.</p>' + SPREAD_HELP +
		'<p>With <b>Compare with</b> checked, it is computed in the two periods and the layer is their difference.</p>'
		+ manual('Concepts#maps-aggregation-over-time'),
	'temporal':
		'<ul><li><b>Whole period</b>: the metric of all the images of the period.</li>'
		'<li><b>Each year, then between years</b>: the metric of each year and, then, the <b>Metric between years</b> '
		'of those values. With Maximum and Median, the median of the annual maxima.</li>'
		'<li><b>Each month, then between years</b>: the metric of each month; then, the metric between years of each '
		'month of the calendar (e.g. the mean of all the Julys) and, at the end, the mean of those months.</li></ul>'
		+ manual('Concepts#maps-aggregation-over-time'),
	'interannual':
		'<p>Only with <b>Each year, then between years</b> or <b>Each month, then between years</b>: how the values of '
		'the different years are combined. With <b>Whole period</b> it is not used.</p>'
		'<p>The <b>Standard deviation</b> and the <b>Coefficient of variation</b> between years give the variability '
		'from one year to another: e.g. with <b>Each year</b>, metric <b>Mean</b> and coefficient of variation between '
		'years, how much the annual mean changes from year to year, in %.</p>'
		+ manual('Concepts#maps-aggregation-over-time'),
	'map_kind':
		'<p>What <b>Add the layer to the map</b> adds:</p><ul>'
		'<li><b>Index</b>: the map of the variable, with its values.</li>'
		'<li><b>True colour (RGB)</b>: the red, green and blue surface reflectance of the same images (sensor, period, '
		'season and pixel filters) and of the same pixels as the index (also those of <b>Only the pixels where</b>), '
		'with the same <b>Metric</b>, <b>Temporal aggregation</b> and <b>Metric between years</b>: a GeoTIFF with the '
		'bands red, green and blue, the three stretched together between their percentiles 2 and 98 (or those of the '
		'<b>Colour range</b>, if changed), so that the colours keep their balance. With <b>Minimum</b> and <b>Maximum</b>, the colours of the image where the '
		'variable is lowest or highest on each pixel.</li>'
		'<li><b>Both</b>: the true colour and, on top of it, the index, on the same pixels.</li></ul>'
		'<p>Only the variables of Sentinel-2 and Landsat and the cloud frequency of MODIS have a true colour: not the '
		'fixed layers, the climate, the other products of MODIS (their NDVI and EVI have no green band), the data of '
		'Earth Engine given by their ID nor the difference of <b>Compare with</b>.</p>'
		+ manual('QGIS-plugin#4-add-the-map'),
	'map_colours':
		COLOUR_RANGE + '<p>With <b>Compare with</b>, the difference is painted symmetric around 0, up to the largest of '
		'its two percentiles in absolute value. With <b>Layer</b> True colour (RGB) alone, the percentiles (if changed: '
		'otherwise 2 and 98) and the min and max are those of the reflectance of the three bands; with <b>Both</b>, the '
		'colour range is that of the index, and the true colour keeps its percentiles 2 and 98. The same range for the '
		'maps of a time series (<b>Add to the map</b> of its window).</p>' + manual('QGIS-plugin#4-add-the-map'),
	'map_same':
		'<p>The maps that <b>Add to the map</b> of the window of a time series or of a trend table adds, one per step '
		'or part of the year: checked (by default), all of them with the colours of the first map added (and its true '
		'colour, the stretch of the first true colour), so that they can be compared, as the frames of an animation; '
		'unchecked, each map with its own colours (its own percentiles of the <b>Colour range</b>: of the group Map for '
		'a series, of the group Trends for trends), which shows the patterns of each date better.</p>' + manual('QGIS-plugin#4-add-the-map'),
	'resolution':
		'<p>Pixel size of the GeoTIFF of <b>Map (GeoTIFF)</b>, in meters. With 0, <i>that of the data</i>: 10 m in '
		'Sentinel-2 (20 m for the variables that read its bands of 20 m: LSWI, MSI, NDSI, NDCI, Chl-a, CLre, CLreB7, NBR, the albedo, the '
		'snow cover frequency and days and the burn severity), 30 m in Landsat and from 250 m to 4.6 km in MODIS. A '
		'bigger pixel gives a smaller file and a faster export.</p>'
		'<p>The export to Google Drive keeps the pixels of the data also in a large area (more than 100,000 km²): it is '
		'the way to its full resolution.</p>'
		'<p>The layers of <b>Add the layer to the map</b> do not use it: they always have the resolution of the data, '
		'or of 1 to 10 km in a large area (a country, a biome, most seas), up to 4 million pixels. For a bigger '
		'region, before computing anything, a warning says by how much the map exceeds the limit and which sensors '
		'of the variable fit: choose one of them, a smaller region or the export to Google Drive.</p>' + manual('QGIS-plugin#8-export-to-google-drive'),
	'folder':
		'<p>Folder of your Google Drive where Earth Engine leaves the files; if it does not exist, Earth Engine makes '
		'it. The exports have no size limit and go on in Earth Engine even if you close QGIS. The panel follows each '
		'task and tells you when it ends; with Google Drive for desktop, the GeoTIFF is added to the project as soon as '
		'it is synced.</p>'
		'<p>Exporting needs your Google account and your project (in <b>Project</b>, tab Data): the shared account of '
		'MonitorEO cannot export, because the files go to the Google Drive of the account that computes.</p>'
		'<p>The map uses the options of the group <b>Map</b> (tab Maps), and the series, those of the group <b>Time '
		'series</b> (tab Series).</p>'
		+ manual('QGIS-plugin#8-export-to-google-drive'),
	'fire_sensor':
		'<p>The images of the burn severity: <b>Sentinel-2</b> (20 m, since 2017) or <b>Landsat</b> (30 m, since 1984, '
		'for old fires). Sentinel-2 uses its bands B8A (narrow NIR, as that of Landsat OLI) and B12, of 20 m, with '
		'every index: until MonitorEO v0.3.127 the dNBR and the RdNBR used B8, so their values are not comparable with '
		'those of earlier versions (the thresholds of the classes do not change).</p>'
		'<p>Only with the index <b>RdNBR</b>, also <b>MODIS Terra</b> (since 2000) or <b>MODIS Aqua</b> (since '
		'2002): bands 2 and 7 of their daily surface reflectance (MOD09GA, MYD09GA), of 500 m (Veraverbeke et al. '
		'2010), for big fires or when the other images are too cloudy. The classes of the RdNBR come from Landsat (30 '
		'm): a pixel of 500 m mixes burned and unburned land, so its RdNBR is less extreme, the hectares of each class '
		'are approximate and small fires are missed.</p>'
		'<p>It uses the group <b>Pixel filters</b> (tab Data: <b>Remove pixels with</b>; those you chose, also '
		'while a variable with fixed filters greys them out; the water, the permanent water of the JRC Global Surface '
		'Water, as the water flagged in each image takes burned land for water) and its conditions of '
		'<b>Only the pixels where</b>, over the period before the fire. The region is that of the group '
		'<b>Region</b>, always on the pixels of the data: as the maps, up to 4 million pixels (a bigger region gets a '
		'warning, before computing anything).</p>'
		+ cite_html([references.get('howe2022'), references.get('veraverbeke2010'), references.get('pekel2016')])
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
	'fire_index':
		'<ul><li><b>dNBR</b>: NBR before the fire minus NBR after it, in the 7 classes of the USGS (Key &amp; Benson '
		'2006), from enhanced regrowth to high severity. The window gives the hectares of each class over each '
		'feature of the region and the burned area (dNBR ≥ 0.1); the layer, the band <i>severity</i> with the colour '
		'of each class.</li>'
		'<li><b>RBR</b> (Relativized Burn Ratio, Parks et al. 2014): dNBR / (NBR before + 1.001), a continuous index '
		'without classes, also for vegetation that was sparse before the fire; without phenological correction and '
		'without the factor 1000 of the articles. The window gives its mean, median, standard deviation, coefficient of '
		'variation (%), percentiles 10 and 90, minimum and maximum; the layer, from red (burned) to green (regrowth), '
		'from -0.5 to 0.5.</li>'
		'<li><b>RdNBR</b> (relative dNBR, Miller &amp; Thode 2007): dNBR / sqrt(|NBR before|), with |NBR before| at '
		'least 0.001 (Howe et al. 2022): the change relative to the vegetation before the fire, so that a fire that '
		'kills sparse vegetation is as severe as one that kills dense vegetation. In the 4 classes of the article (its '
		'Table 4): <i>unchanged</i> (RdNBR &lt; 0.069), <i>low severity</i> '
		'(0.069 to 0.316), <i>moderate severity</i> (0.316 to 0.641) and <i>high severity</i> (≥ 0.641). '
		'<i>Unchanged</i> is not <i>unburned</i>: one year after the fire the area could not be told from before it. '
		'The window gives the hectares of each class over each feature of the region, the changed area (RdNBR ≥ '
		'0.069, the classes low to high) and the mean, median, standard deviation, coefficient of variation (%), '
		'percentiles 10 and 90, minimum and maximum of the RdNBR; '
		'the layer, the band <i>severity</i> with the colour of each class. On the scale of the dNBR of MonitorEO, '
		'without the factor 1000 of the article (0.641 here is 641 there), and without its offset (the dNBR of '
		'unburned land outside the fire) unless <b>Offset region</b> gives it, as the dNBR and the RBR. The classes were calibrated with Landsat TM (30 m) '
		'and field plots (composite burn index) of 14 fires of the Sierra Nevada of California, mostly in conifer '
		'and live oak forests (also pinyon pine and sagebrush), measured one year after the fire: they fit best a period after the fire about one year later, in '
		'the same season as the period before, and other vegetation may need other thresholds. With MODIS (500 m) they '
		'are approximate.</li></ul>'
		'<p>The GeoTIFF also has the bands dnbr, nbr_before and nbr_after (and rdnbr, with the RdNBR; query them with '
		'<b>Identify Features</b>).</p>'
		+ cite_html(method_references('burn_severity') + method_references('rbr') + method_references('rdnbr'))
		+ manual('Concepts#burn-severity-dnbr'),
	'fire_perimeter':
		'<p><b>Perimeter</b>: also the polygons of the burned area, in a layer over the severity (a temporary '
		'GeoPackage; <b>Save perimeter…</b> in the window of the result keeps it). Choose it in <b>Region</b> → '
		'<b>Layer</b> to compute other analyses inside the fire, e.g. the NDVI of the years after it.</p>'
		'<p>A pixel is burned from the value of <b>Burned from</b>; empty, from that of the classes of the index: '
		'dNBR ≥ 0.1 (low severity and above) or RdNBR ≥ 0.069 (changed). The RBR has no classes: write the value. The '
		'burned pixels that touch, even by a corner, form a patch; the patches of less than <b>smallest</b> (1 ha by '
		'default) are left out (isolated pixels of harvests or clouds left), and the unburned islands of less than it '
		'inside them filled; 0 keeps every pixel. A feature for each feature of the region, with its hectares.</p>'
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
	'fire_keep':
		'<p><b>Keep</b>: which burned patches the perimeter keeps. Over a large region (a park, a municipality) other '
		'patches pass <b>Burned from</b> too: other fires, harvests, pastures that dried between both periods. <b>The '
		'largest patch</b> keeps only the biggest one; <b>the patch nearest to a point</b> keeps the one that contains '
		'the point (or the nearest to it): write the point, in the fire, as <i>lon, lat</i> in degrees. The hectares of '
		'the classes are still those of the whole region: choose the perimeter as the region and compute again for '
		'those of the fire alone.</p>',
	'fire_offset':
		'<p><b>Offset region</b>: a layer of polygons of unburned land near the fire, of the same vegetation (e.g. a '
		'ring around it without the fire). Its median dNBR, the change between both periods that is not the fire '
		'(phenology, drought, the drying of pastures and heath), is subtracted from the dNBR before its classes, the RBR '
		'and the RdNBR, as the offset of Miller &amp; Thode (2007) and Parks et al. (2014). The window of the result '
		'gives it. <i>none</i>: without offset.</p>',
	'fire_before':
		'<p>A period <b>before the fire</b>, without it: the median of its images on each pixel is the NBR before. A '
		'few weeks or months of the same season, e.g. the 2 months before the fire, so that clouds leave clear '
		'images.</p>'
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
	'fire_after':
		'<p>A period <b>after the fire</b>, once it is out: the median of its images is the NBR after. The 1 or 2 '
		'months after it ends measure the first effects; a year later (the same season), the effects that last.</p>'
		'<p>For the classes of the <b>RdNBR</b>, about one year after the fire, in the same season as the period '
		'before it, as in Miller &amp; Thode 2007, whose classes come from field plots measured one year after the '
		'fire.</p>'
		'<p>At first, those of the example of the manual: the fire of August 2023 in Teide National Park.</p>'
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
	'fire_metric':
		'<p>The metric of the images of each period on each pixel, the NBR before and after: the <b>median</b> by '
		'default, which leaves out the clouds and shadows that the filters miss; the mean, the minimum, the maximum or a '
		'percentile instead (the parameter <code>metric</code>).</p>'
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
	'fire_season':
		'<p>With the check box <b>only</b>, only the days between those two dates (MM-DD) of each year count, in both '
		'periods (the parameter <code>season</code>): e.g. the summers of two years, before and after the fire, so that '
		'the vegetation is compared in the same season.</p>'
		+ manual('QGIS-plugin#9-burn-severity-of-a-fire'),
}


def describe(v):
	"""Description of the catalog of V, an item of services.list_variables, with the English names of the catalog."""
	return services.describe_variable(v['variable'], v['sensor'], v['collection'], lang='en')


def filter_lines(v, d):
	"""The filters that can be applied to V (described by D), without those that remove what it measures, which the
	panel unchecks and greys out (variable_changed)."""
	names = [FILTER_NAMES[f] for f in sensors.FILTERS if d['pixel_filters'].get(f)]
	if d.get('static'):  # elevation, slope: an image, without filters
		return [f"{v['variable']} of {v['sensor']} has no pixel filters: it is a fixed layer, without dates."]
	if d.get('fixed_filters') is not None:  # the snow cover frequency: always without clouds and water
		return [f"{v['variable']} of {v['sensor']} has fixed filters, which cannot be changed: it always removes "
		        f"{' and '.join(names)}."]
	measured = [f for f in d['measures'] if d['pixel_filters'].get(f)]
	names = [FILTER_NAMES[f] for f in sensors.FILTERS if d['pixel_filters'].get(f) and f not in measured]
	out = [f"With {v['variable']} of {v['sensor']} you can remove: {', '.join(names) or 'no filter'}."]
	for f in measured:
		out.append(f"<b>{v['variable']} measures {MEASURED[f]}</b>: the filter of {FILTER_NAMES[f]}, which would remove "
		           "it, is unchecked and greyed out.")
	return out


def data_use(d):
	"""How the panel can use the data D read (services.describe_asset), in the words of its list Use as (the 'how' of
	describe_asset gives the arguments of the services instead): an image, only as a fixed image; a collection with
	dates, as images with dates or as the mosaic of its images; a collection without dates (tiles), as their mosaic."""
	if d.get('type') == 'image':
		return 'an image: use it as Fixed image (image), only its maps and their statistics'
	if d.get('use') == 'collection':
		return ('a collection of images with dates: use it as Images with dates (collection), with maps, time series, '
		        'trends and comparisons, or as Fixed image (image), the mosaic of its images')
	return 'a collection of images without dates (tiles): use it as Fixed image (image), the mosaic of its tiles'


def data_summary(d, read=True):
	"""What the panel says under the options of the data of Earth Engine D (services.describe_asset; without READ,
	the record of a dataset of the GEE Community Catalog not read yet): its title, source, provider, licence and page,
	its dates and how it is used (data_use)."""
	parts = [x for x in (d.get('source'), d.get('provider'), d.get('licence') and f"licence {d['licence']}") if x]
	line = f"<b>{esc(d.get('title') or d.get('asset') or '')}</b>" + ''.join(f' · {esc(x)}' for x in parts)
	if d.get('page'):
		line += f""" · <a href="{esc(d['page'])}">its page</a>"""
	lines = [line]
	dates = d.get('dates') or [None, None]
	if dates[0]:
		lines.append(f"Dates: {esc(dates[0])} to {esc(dates[1])}" if dates[1] else f"Dates: from {esc(dates[0])}")
		if d.get('cadence'):
			lines[-1] += f", every {esc(d['cadence'])}"
	if not read:
		lines.append('Reading its bands in Earth Engine…')
	elif d.get('type'):
		use = data_use(d)
		lines.append(esc(use[:1].upper() + use[1:]) + '.')
	return '<br>'.join(lines)


def band_lines(b):
	"""What the record of the data says of the band B (one of the bands of services.describe_asset)."""
	lines = []
	what = [b.get('description'), b.get('units') and f"unit in its record: {b['units']}",
	        b.get('resolution_m') and f"pixel of {b['resolution_m']:g} m", b.get('data_type')]
	if any(what):
		lines.append(f"Band {esc(b['band'])}: " + '; '.join(esc(x) for x in what if x) + '.')
	classes = b.get('classes') or {}
	if classes:
		shown = '; '.join(f'{esc(k)} {esc(v)}' for k, v in list(classes.items())[:12])
		lines.append(f"Classes: {shown}" + ('; and more.' if len(classes) > 12 else '.'))
	return lines


def data_help(v, info=None):
	"""Help of the data of Earth Engine given by their ID: with V the entry of those data in the list Variable of the
	panel (dock.custom_entry), what is chosen and, once read (INFO: what services.describe_asset said of it), what its
	record says of it and of its band (of each band combined, with band_reducer), its notes and how to cite it; then
	the general text. With a variable of the catalog, the general text."""
	v = v or {}
	if not v.get('custom') or not v.get('asset'):
		return HELP['asset']
	band, reducer = v.get('band'), v.get('band_reducer')
	bands = list(v.get('bands') or ([band] if band else []))
	use = 'images with dates (collection)' if v.get('use') == 'collection' else 'a fixed image (image)'
	if reducer:  # several bands combined on each pixel: 'the sum of the bands aet and def'
		what = (f", <b>{esc(variables.band_words({'band': bands, 'band_reducer': reducer}))}</b> on each pixel"
		        if len(bands) > 1 else ', fewer than two bands checked to combine')
	else:
		what = f", band <b>{esc(band)}</b>" if band else ', no band chosen'
	lines = [f"<b>{esc(v['asset'])}</b>{what}, as {use}.",
	         f"Values: stored × {esc(v.get('band_scale') or '1')} + {esc(v.get('band_offset') or '0')}"
	         f"{' (each band, before they are combined)' if reducer else ''}; unit: "
	         f"{esc(v.get('unit') or 'not given')}. No pixel filters: these data keep only their own mask."]
	if v.get('static'):
		lines.append('<b>A fixed image, without dates</b>: only its map (Map and Export to Google Drive); the period, '
		             'the metrics, the time series and the trends do not apply.')
	refs, credits = (), ()
	if info:
		lines.append(data_summary(info))
		for b in info.get('bands') or []:
			if b.get('band') in bands:  # the band chosen, or each of those combined
				lines += band_lines(b)
		# its notes, but that on the bands with classes in the words of the panel (CLASSES): describe_asset names the
		# metric mode, which the panel does not offer
		coded = any(b.get('classes') or b.get('bitmask') for b in info.get('bands') or [])
		lines += [esc(n) for n in info.get('notes') or [] if 'classes' not in n.lower()] + ([CLASSES] if coded else [])
		refs, credits = info.get('references') or (), info.get('credits') or ()
	else:
		lines.append('Press <b>Read</b> to see what it is, its bands and how to cite it.')
	return ''.join(f'<p>{line}</p>' for line in lines) + \
		cite_html(refs, credits, 'References of its data (cite them with its results)') + HELP['asset']


def variable_help(v, info=None):
	"""Help of the variable: the general text and the variable V chosen (the data of Earth Engine given by their ID:
	data_help, with INFO, what services.describe_asset said of them)."""
	if (v or {}).get('custom'):
		return data_help(v, info)
	d = describe(v)
	lines = [f"<b>{v['variable']} · {v['sensor']}</b>: {d['name']} ({d['group']}).",
	         f"Unit: {v['unit'].strip('[]')}. Pixel of {v['resolution_m']} m. Dates: "
	         f"{v['dates']}. "
	         + (f"Collections: {' up to its last image, then '.join(v['datasets'])}." if v.get('datasets') else
	            f"Collection: {v['collection']}.")] + filter_lines(v, d)
	if d.get('metric'):  # the snow cover frequency: how it is computed, and its only metric
		lines += [d['notes'].get('ft', ''), f"<b>Only with the metric {d['metric']}</b>: {d['notes'].get('metric', '')}."]
	if d.get('static'):  # elevation, slope: only maps
		lines += [d['notes'].get('ft', ''), '<b>A fixed layer, without dates</b>: only its map (Map and Export to Google '
		          'Drive); the period, the metrics, the time series and the trends do not apply.']
	if d.get('categorical'):  # the ecoregions, the biomes: class codes
		lines.append(f"<b>A categorical layer, of {d['n_classes']} classes</b>: its map has the colour of each class and "
		             'the legend of those in the region; the statistic of a region is its majority class; Area by class '
		             'gives the area of each class (Classes of a categorical layer), Gradients its classes as zones, and '
		             '«Only the pixels where» keeps or leaves out some classes. No profile along a line.')
	return HELP['variable'] + ''.join(f'<p>{line}</p>' for line in lines) + \
		cite_html(d.get('references'), d.get('credits'),
		          'References of its formula and its data (cite them with its results)') + \
		manual('Concepts#variables')


def filters_help(v):
	"""Help of the pixel filters, with those of the variable V chosen (none for the data of Earth Engine given by
	their ID)."""
	if (v or {}).get('custom'):
		return HELP['filters'] + (f"<p>{esc(v.get('name') or 'These data')}: the data of Earth Engine outside the "
		                          'catalog keep only their own mask (e.g. that of their missing values); the pixel '
		                          'filters are for the variables of the catalog.</p>') + \
			manual('Concepts#earth-engine-data-by-its-id')
	lines = filter_lines(v, describe(v))
	return HELP['filters'] + ''.join(f'<p>{line}</p>' for line in lines) + manual('Concepts#per-pixel-filters')
