# Needs the Python package monitoreo in the Python of reticulate (RETICULATE_PYTHON) and, for the tests with
# Earth Engine, EE_PROJECT.

skip_if_no_python <- function() {
  skip_if_not(reticulate::py_module_available("monitoreo"), "Python package monitoreo not available")
}

test_that("catalog and regions", {
  skip_if_no_python()
  v <- mo_variables(sensor = "Sentinel-2")
  expect_true(all(v$sensor == "Sentinel-2"))
  expect_true("NDVI" %in% v$variable)
  expect_equal(mo_describe("NDSI", "Modis")$measures, "snow")
  expect_equal(mo_describe("SCF", "Landsat")$metric, "mean")  # snow cover frequency: only the mean
  expect_equal(unlist(mo_describe("SCF", "Landsat")$fixed_filters), c("clouds", "water"))  # always, fixed
  expect_true(mo_describe("SLOPE", "Copernicus")$static)  # elevation and slope: fixed layers, without dates
  expect_error(mo_time_series(mo_bbox(-3.4, 37.0, -3.3, 37.1), "ELEVATION", "Copernicus", "2020-01-01", "2020-12-31"),
               "fixed layer, without dates")
  # the topographic wetness index of MERIT Hydro: a fixed layer too, of the theme Terrain
  twi <- mo_describe("TWI", "MERIT Hydro")
  expect_true(twi$static)
  expect_equal(twi$unit, "[unitless]")
  expect_equal(mo_variables(sensor = "merit hydro")$variable, "TWI")  # case and spaces do not matter
  expect_true("TWI" %in% mo_variables(theme = "terrain")$variable)
  expect_error(mo_time_series(mo_bbox(-3.4, 37.0, -3.3, 37.1), "TWI", "MERIT Hydro", "2020-01-01", "2020-12-31"),
               "fixed layer, without dates")
  expect_error(mo_map_layer(mo_bbox(-3.4, 37.0, -3.3, 37.1), "SCF", "Landsat", "2020-10-01", "2021-05-31",
                            metric = "median"), "only takes the metric 'mean'")
  # true colour: the variables of Sentinel-2 and Landsat and the cloud frequency of MODIS, refused before Earth Engine
  expect_true(isTRUE(v$rgb[v$variable == "NDVI"]))
  expect_true(mo_describe("NDVI", "Sentinel-2")$rgb)
  expect_false(mo_describe("NDVI", "Modis")$rgb)  # MOD13Q1 has no green band
  expect_error(mo_rgb_map(mo_bbox(-3.4, 37.0, -3.3, 37.1), "NDVI", "Modis", "2020-01-01", "2020-12-31"),
               "has no true colour")
  expect_error(mo_rgb_map(mo_bbox(-3.4, 37.0, -3.3, 37.1), "ELEVATION", "Copernicus"), "fixed layer")
  expect_error(mo_download_rgb(mo_bbox(-3.4, 37.0, -3.3, 37.1), "NDVI", "Sentinel-2", "2020-06-01", "2020-06-30",
                               tempfile(fileext = ".tif"), metric = "std"), "is not a colour")
  expect_error(mo_image(mo_bbox(-3.4, 37.0, -3.3, 37.1), "NDVI", "Modis", "2020-01-01", "2020-12-31", rgb = TRUE),
               "has no true colour")
  expect_equal(mo_bbox(-3.6, 36.8, -3.5, 36.9)$bbox[[3]], -3.5)
  expect_equal(mo_wdpa(c(1, 2))$wdpa_id, list(1L, 2L))
  expect_equal(mo_country("esp"), list(country = list("ESP")))
  expect_equal(mo_admin(141938, level = 2), list(admin2 = list(141938L)))
  expect_equal(mo_island(2.9, 39.6)$island_at, list(2.9, 39.6))
  expect_equal(mo_ems("EMSR375", product = "grading"), list(ems = "EMSR375", product = "grading"))
  expect_equal(mo_effis(c(17545, 18345)), list(effis_id = list(17545L, 18345L)))
  expect_equal(mo_wfs("https://si.icnf.pt/wfs/areas_ardidas", "BDG:ardida_2022", cql_filter = "AreaHaSIG > 10000"),
               list(wfs = "https://si.icnf.pt/wfs/areas_ardidas", layer = "BDG:ardida_2022",
                    cql_filter = "AreaHaSIG > 10000"))
  expect_equal(mo_url("https://example.org/fires.zip", dissolve = TRUE),
               list(url = "https://example.org/fires.zip", dissolve = TRUE))
  expect_equal(mo_sea(3324), list(sea = list(3324L)))  # a sea of the IHO, by its MRGID or its name
  expect_equal(mo_sea(c("Alboran Sea", "Ligurian Sea")), list(sea = list("Alboran Sea", "Ligurian Sea")))
  expect_equal(mo_sea(lon = -2.5, lat = 36), list(sea_at = list(-2.5, 36)))
  expect_equal(mo_admin("18134", level = 3), list(admin3 = list("18134")))  # a municipality of Spain (INE code)
  expect_equal(mo_admin(4001, level = 3), list(admin3 = list("04001")))  # its 5 digits, with the zero
  expect_error(mo_admin(1, level = 4))
  expect_error(mo_admin("Granada", level = 2), "codes of FAO GAUL")  # not a code that would be NA
  expect_equal(mo_ecoregion(793), list(ecoregion_id = list(793L)))
  expect_equal(mo_ecoregion(lon = -3.3, lat = 37.1), list(ecoregion_at = list(-3.3, 37.1)))
  # a biome of RESOLVE 2017 by its code or at a point, and only its part within another region
  expect_equal(mo_biome(12), list(biome_id = list(12L)))
  expect_equal(mo_biome(c(12, 4))$biome_id, list(12L, 4L))
  expect_equal(mo_biome(lon = -3.3, lat = 37.1)$biome_at, list(-3.3, 37.1))
  expect_null(mo_biome(12)$within)
  expect_equal(mo_biome(12, within = mo_country("esp")),
               list(biome_id = list(12L), within = list(country = list("ESP"))))
  expect_equal(mo_biome(lon = -3.3, lat = 37.1, within = mo_bbox(-4, 36.5, -2.5, 37.5))$within$bbox[[1]], -4)
})

test_that("boxes and points with a name", {
  expect_equal(mo_bbox(1, 2, 3, 4), list(bbox = list(1, 2, 3, 4)))
  expect_equal(mo_bbox(1, 2, 3, 4, name = "Coca"), list(bbox = list(1, 2, 3, 4), name = "Coca"))
  expect_equal(mo_point(1, 2, name = "plot")$name, "plot")
  boxes <- mo_boxes("Casa de Campo" = c(1, 2, 3, 4), Coca = c(5, 6, 7, 8))
  expect_equal(boxes, list(boxes = list("Casa de Campo" = list(1, 2, 3, 4), Coca = list(5, 6, 7, 8))))
  expect_equal(mo_boxes(list("Casa de Campo" = c(1, 2, 3, 4), Coca = c(5, 6, 7, 8))), boxes)
  expect_error(mo_boxes(c(1, 2, 3, 4)), "with its name")
  expect_error(mo_boxes(Coca = c(1, 2, 3, 4), Coca = c(5, 6, 7, 8)), "name of its own")
})

test_that("references", {
  out <- capture.output(refs <- mo_references())
  expect_length(refs, 2)
  expect_match(refs[1], "zenodo.23814894")
  expect_match(refs[2], "^Gorelick, N.*10.1016/j.rse.2017.06.031$")
  df <- monitoreo:::cited(data.frame(a = 1), list(references = list(list(text = "A. (2020). T. https://doi.org/1")),
                                                  credits = list("Credit")))
  expect_equal(capture.output(mo_references(df)), c("A. (2020). T. https://doi.org/1", "Credit"))
  expect_error(mo_references(data.frame(a = 1)), "no references")
  expect_match(paste(capture.output(mo_about()), collapse = " "), "Google Earth Engine: Planetary-scale")
  skip_if_no_python()
  d <- mo_describe("NDVI", "Sentinel-2")
  refs <- capture.output(mo_references(d))
  expect_true(any(grepl("^Tucker, C. J. \\(1979\\).*https://doi.org/10.1016/0034-4257\\(79\\)90013-0$", refs)))
  expect_true(any(grepl("Copernicus Sentinel data", refs)))
})

test_that("leaflet with several maps: the true colour, then the index on top", {
  skip_if_not_installed("leaflet")
  rgb <- list(url = "https://ee/rgb/{z}/{x}/{y}", bands = list("red", "green", "blue"), min = 0.0123, max = 0.2876,
              name = "NDVI Sentinel-2 | 2023-06-01 / 2023-08-31 (median), true colour")
  ndvi <- list(url = "https://ee/ndvi/{z}/{x}/{y}", min = 0.1, max = 0.8, palette = list("000080", "800000"),
               name = "NDVI Sentinel-2 | 2023-06-01 / 2023-08-31 (median)")
  calls <- function(m) vapply(m$x$calls, function(k) k$method, "")
  one <- mo_leaflet(ndvi)  # as before: one map, without control of layers
  expect_equal(calls(one), c("addProviderTiles", "addTiles"))
  expect_equal(one$x$calls[[2]]$args[[1]], ndvi$url)
  both <- mo_leaflet(rgb, ndvi)
  expect_equal(calls(both), c("addProviderTiles", "addTiles", "addControl", "addTiles", "addLayersControl"))
  expect_equal(both$x$calls[[2]]$args[[1]], rgb$url)
  expect_equal(both$x$calls[[3]]$args[[1]], "True colour (red, green, blue): reflectance from 0.0123 to 0.288")
  expect_equal(both$x$calls[[4]]$args[[1]], ndvi$url)
  expect_equal(unlist(both$x$calls[[5]]$args[[2]]), c(rgb$name, ndvi$name))
  expect_equal(mo_leaflet(list(rgb, ndvi))$x$calls, both$x$calls)  # a list of maps, the same
})

test_that("the land cover maps of the land cover masks, without Earth Engine", {
  skip_if_no_python()
  lc <- mo_landcover_maps()
  expect_s3_class(lc$classes, "data.frame")
  expect_true(all(c("water", "built", "cropland") %in% lc$classes$key))
  keys <- vapply(lc$maps, function(m) m$key, "")
  expect_true(all(c("WorldCover", "DynamicWorld", "CORINE", "MODIS") %in% keys))
  corine <- lc$maps[[which(keys == "CORINE")]]
  expect_true(any(grepl("^511 ", corine$classes$water)))
  expect_match(mo_landcover_maps("es")$classes$name[lc$classes$key == "water"], "Agua")
  expect_true(length(lc$references) > 0)
})

test_that("the classes of the categorical layers (ecoregions, biomes), without Earth Engine", {
  skip_if_no_python()
  b <- mo_classes("BIOME")
  expect_s3_class(b, "data.frame")
  expect_equal(nrow(b), 15)
  expect_equal(b$name[b$code == 99], "Rock and Ice")  # a code of MonitorEO
  expect_equal(mo_classes("BIOME", lang = "es")$name[b$code == 12], "Bosques, bosques abiertos y matorrales mediterráneos")
  e <- mo_classes("ECOREGION", text = "Iberian")
  expect_true(all(grepl("Iberian", e$name)) && all(e$group == 12))
  expect_equal(nrow(mo_classes("ECOREGION")), 847)
  expect_error(mo_classes("NDVI", "Modis"), "not a categorical layer")
})

test_that("the GEE Community Catalog by its themes, without Earth Engine", {
  skip_if_no_python()
  th <- mo_community_themes()
  expect_s3_class(th, "data.frame")
  expect_equal(names(th), c("theme", "name", "datasets"))
  expect_true(all(th$datasets > 0))
  es <- mo_community_themes("es")
  expect_equal(es$theme, th$theme)  # the names of the catalog, for mo_community(), in any language
  expect_equal(es$name[es$theme == "Hydrology"], "Hidrología")
  dem <- mo_community(text = "fabdem")
  expect_equal(dem$id, "projects/sat-io/open-datasets/FABDEM")
  expect_equal(dem$type, "image_collection")
  expect_match(dem$docs, "^https://gee-community-catalog.org/")
  fire <- mo_community("incendios")  # a theme by a part of its name in Spanish
  expect_true(nrow(fire) > 0 && all(fire$theme == "Fire Monitoring and Analysis"))
  img <- mo_community(kind = "image", limit = 5)
  expect_equal(nrow(img), 5)
  expect_true(all(img$type == "image"))
  expect_equal(nrow(mo_community(theme = "Hydrology", text = "no dataset has these words")), 0)
  expect_error(mo_community("mountains"), "unknown theme")
  expect_error(mo_community(kind = "table"), "unknown kind")
  # the two themes of the menus without variables of the catalog point to these functions, in the words of R (its
  # functions and arguments), not those of the services, the MCP server or the command line
  themes <- list(community = "mo_community_themes() lists its themes and mo_community() their datasets",
                 earth_engine = "mo_asset(ID) describes it",
                 " Earth Engine data (by its ID) " = "mo_asset(ID) describes it")
  # its name in Spanish, in UTF-8 whatever the locale (a literal would not be read in UTF-8 in the locale C)
  themes[[paste0("Cat", intToUtf8(0xe1), "logo de la comunidad de GEE")]] <- "mo_community_themes() lists its themes"
  for (theme in names(themes)) {
    e <- tryCatch(mo_variables(theme = theme), error = identity)
    expect_s3_class(e, "simpleError")  # an error of R, before the services
    expect_match(conditionMessage(e), "has no variables of the catalog: ", fixed = TRUE)
    expect_match(conditionMessage(e), themes[[theme]], fixed = TRUE)
    expect_match(conditionMessage(e), "then compute it with its ID as collection (or image) and its band",
                 fixed = TRUE)
    expect_no_match(conditionMessage(e), "describe_asset|(?<!mo_)community_(themes|datasets)|collection=|--",
                    perl = TRUE)
  }
  expect_error(mo_variables(theme = "mountains"), "unknown theme")
  expect_true(nrow(mo_variables(theme = "climate")) > 0)
})

test_that("data of Earth Engine by its ID: the arguments reach the services by name", {
  calls <- list()
  answer <- function(tool) function(...) {
    calls[[tool]] <<- list(...)
    list(rows = list(), yearly = list(), profile = list(), title = tool, unit = "mm", references = list(),
         credits = list())
  }
  tools <- c("time_series", "time_series_to_drive", "map_layer", "region_stats", "export_image", "download_image",
             "trend_table", "trend_map", "download_trend", "compare_series", "compare_map", "download_comparison")
  local_mocked_bindings(services = function() stats::setNames(lapply(tools, answer), tools), .package = "monitoreo")
  region <- mo_bbox(-3.4, 37.0, -3.3, 37.1)
  pr <- list(collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", band_scale = 0.1, band_offset = 0,
             unit = "mm month-1")
  # with terrain, its unit is degree (the slope and the aspect are in degrees, whatever the band)
  bio <- list(image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, band_offset = 0, unit = "degree",
              terrain = "slope")
  periods <- list(start = "1991-01-01", end = "2000-12-31", other_start = "2011-01-01", other_end = "2020-12-31")
  run <- function(f, ..., data) do.call(f, c(list(region, ...), data))
  run(mo_time_series, start = "2020-01-01", end = "2020-12-31", data = pr)
  run(mo_export_time_series, start = "2020-01-01", end = "2020-12-31", data = pr)
  run(mo_trend_table, start = "2001-01-01", end = "2020-12-31", data = pr)
  run(mo_trend_map, start = "2001-01-01", end = "2020-12-31", data = pr)
  run(mo_download_trend, start = "2001-01-01", end = "2020-12-31", path = "trend.tif", data = pr)
  run(mo_compare_series, data = c(periods, pr))
  run(mo_compare_map, data = c(periods, pr))
  run(mo_download_comparison, path = "comparison.tif", data = c(periods, pr))
  run(mo_map_layer, data = bio)
  run(mo_region_stats, data = bio)
  run(mo_export_image, data = bio)
  run(mo_download_image, path = "bio01.tif", data = bio)
  expect_setequal(names(calls), tools)
  for (tool in tools) {
    sent <- calls[[tool]]
    data <- if (tool %in% c("map_layer", "region_stats", "export_image", "download_image")) bio else pr
    expect_equal(sent[names(data)], data, info = tool)  # by name
    expect_null(sent[[2]])  # variable and sensor (by position, as before): None
    expect_null(sent[[3]])
  }
  expect_true("image" %in% names(calls$time_series) && is.null(calls$time_series[["image"]]))
  expect_false("terrain" %in% names(calls$trend_table))  # only where an image can be computed
  # the trend test, by name ("mk" by default), also where the call is by position (download_trend)
  for (tool in c("trend_table", "trend_map", "download_trend")) expect_equal(calls[[tool]]$test, "mk", info = tool)
  mo_download_trend(region, "NDVI", "Modis", "2001-01-01", "2020-12-31", "t.tif", test = "tfpw", alpha = 0.05)
  expect_equal(calls$download_trend[c("test", "path", "crs")], list(test = "tfpw", path = "t.tif", crs = "auto"))
  expect_equal(calls$download_trend[[11]], 0.05)  # alpha, by position
  mo_trend_table(region, "NDVI", "Modis", "2001-01-01", "2020-12-31", test = "hamed-rao")
  expect_equal(calls$trend_table$test, "hamed-rao")
  mo_trend_map(region, "NDVI", "Modis", "2001-01-01", "2020-12-31", test = "mk-ar1")
  expect_equal(calls$trend_map$test, "mk-ar1")
  # the calls of the variables of the catalog, by position, as before
  mo_time_series(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", "annual")
  expect_equal(unname(calls$time_series[1:6]), list(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", "annual"))
  expect_null(calls$time_series[["band"]])
  mo_map_layer(region, "ELEVATION", "Copernicus")
  expect_equal(unname(calls$map_layer[1:5]), list(region, "ELEVATION", "Copernicus", NULL, NULL))
  # neither a variable nor data of Earth Engine, or both mixed: a clear error before Python (the words of the MCP
  # server and the command line), and nothing sent to the services
  calls <- list()
  expect_error(mo_time_series(region, start = "2020-01-01", end = "2020-12-31"),
               "give variable and sensor (a variable of the catalog: mo_variables()), or collection or image and band",
               fixed = TRUE)
  expect_error(mo_time_series(region, "NDVI", start = "2020-01-01", end = "2020-12-31"), "give the sensor of NDVI: .*Landsat")
  expect_message(not_contained(list(), "teyde", "protected area"), "No protected area has .teyde. in its name, nor")
  expect_message(not_contained(list(list(closest = TRUE)), "teyde", "x"), "the closest names")
  expect_silent(not_contained(list(list(NAME = "El Teide")), "teide", "x"))
  # an ID of Earth Engine given as the variable (no variable of the catalog has a '/'), with a sensor or without:
  # neither its sensor asked for nor called a variable of the catalog
  not_variable <- paste("IDAHO_EPSCOR/TERRACLIMATE is not a variable of the catalog (mo_variables()): give an ID of",
                        "Earth Engine as collection or image (mo_asset() says which), with band, instead of variable")
  expect_error(mo_time_series(region, "IDAHO_EPSCOR/TERRACLIMATE", start = "2020-01-01", end = "2020-12-31"),
               not_variable, fixed = TRUE)
  expect_error(mo_time_series(region, "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", start = "2020-01-01",
                              end = "2020-12-31"), not_variable, fixed = TRUE)
  expect_error(mo_map_layer(region, "IDAHO_EPSCOR/TERRACLIMATE", "TerraClimate", "2020-01-01", "2020-12-31"),
               not_variable, fixed = TRUE)
  expect_error(mo_trend_table(region, "IDAHO_EPSCOR/TERRACLIMATE", "TerraClimate", "2001-01-01", "2020-12-31",
                              collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr"), not_variable, fixed = TRUE)
  expect_error(mo_image(region, "projects/sat-io/open-datasets/FABDEM", image = "projects/sat-io/open-datasets/FABDEM",
                        band = "b1", terrain = "slope"), "FABDEM is not a variable of the catalog", fixed = TRUE)
  expect_error(mo_map_layer(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", image = "WORLDCLIM/V1/BIO",
                            band = "bio01"), "image, band: only for the data of Earth Engine given by its ID")
  expect_error(mo_region_stats(region, "ELEVATION", "Copernicus", terrain = "slope"), "^terrain: only for the data")
  expect_error(mo_map_layer(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", unit = "1"),
               "NDVI is a variable of the catalog, with its own band, scale and unit")
  expect_error(do.call(mo_time_series, c(list(region, sensor = "Modis", start = "2020-01-01", end = "2020-12-31"), pr)),
               "sensor is for the variables of the catalog")
  expect_error(mo_map_layer(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", image = "WORLDCLIM/V1/BIO",
                            band = "bio01"), "give collection (a collection of images with dates) or image", fixed = TRUE)
  expect_error(mo_trend_table(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", start = "2001-01-01",
                              end = "2020-12-31"), "give band: the band of IDAHO_EPSCOR/TERRACLIMATE")
  expect_error(mo_download_image(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", start = "2020-01-01",
                                 end = "2020-12-31", path = "pr.tif", terrain = "slope"), "terrain is for an image")
  expect_length(calls, 0)
})

test_that("several bands of the data by their ID: combined with band_reducer, with the errors of the package", {
  calls <- list()
  answer <- function(tool) function(...) {
    calls[[tool]] <<- list(...)
    list(rows = list(), yearly = list(), profile = list(), title = tool, unit = "mm", references = list(),
         credits = list())
  }
  tools <- c("time_series", "map_layer", "region_stats", "download_image", "trend_table", "compare_series")
  local_mocked_bindings(services = function() stats::setNames(lapply(tools, answer), tools), .package = "monitoreo")
  region <- mo_bbox(-3.4, 37.0, -3.3, 37.1)
  mo_time_series(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = c("aet", "def"), band_reducer = "sum",
                 band_scale = 0.1, unit = "mm", start = "2020-01-01", end = "2020-12-31")
  expect_equal(calls$time_series[c("band", "band_reducer", "band_scale")],
               list(band = c("aet", "def"), band_reducer = "sum", band_scale = 0.1))
  mo_region_stats(region, image = "WORLDCLIM/V1/BIO", band = "bio05, bio06", band_reducer = "mean")
  expect_equal(calls$region_stats[c("band", "band_reducer")], list(band = "bio05, bio06", band_reducer = "mean"))
  mo_map_layer(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", start = "2020-01-01",
               end = "2020-12-31")
  expect_true("band_reducer" %in% names(calls$map_layer) && is.null(calls$map_layer[["band_reducer"]]))
  calls <- list()
  # the words and the order of monitoreo.variable.check_bands
  expect_error(mo_trend_table(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = c("aet", "def"),
                              start = "2001-01-01", end = "2020-12-31"),
               paste("IDAHO_EPSCOR/TERRACLIMATE: give band_reducer, 'sum' or 'mean', to combine its 2 bands (aet, def)",
                     "into one value on each pixel"), fixed = TRUE)
  expect_error(mo_map_layer(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", band_reducer = "sum",
                            start = "2020-01-01", end = "2020-12-31"),
               "band_reducer combines several bands: give two or more in band (a list, or a text with commas)",
               fixed = TRUE)
  expect_error(mo_map_layer(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "aet,def",
                            band_reducer = "median", start = "2020-01-01", end = "2020-12-31"),
               "unknown band_reducer median: use sum, mean", fixed = TRUE)
  expect_error(mo_region_stats(region, image = "WORLDCLIM/V1/BIO", band = c("bio05", "bio05"), band_reducer = "mean"),
               "band bio05 is given twice: give each band once", fixed = TRUE)
  expect_error(mo_download_image(region, image = "COPERNICUS/DEM/GLO30", band = c("DEM", "edm"), terrain = "slope",
                                 path = "x.tif"),
               "terrain is the slope or the aspect of one band (an elevation): give one band, without band_reducer",
               fixed = TRUE)
  expect_error(mo_map_layer(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", band_reducer = "sum"),
               "band_reducer: only for the data of Earth Engine given by its ID")
  expect_error(mo_time_series(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = " , ", start = "2020-01-01",
                              end = "2020-12-31"),
               "give band: the band of IDAHO_EPSCOR/TERRACLIMATE (one, or several with band_reducer", fixed = TRUE)
  expect_length(calls, 0)
})

test_that("the statistics of the region, also the coefficient of variation, of the images and between the years", {
  sent <- NULL
  answer <- function(...) {
    sent <<- list(...)
    list(rows = list(list(region = "park", mean = 450, cv = 18.5, p90 = 610, n_pixels = 900L)),
         stats = list("mean", "cv", "p90"), title = "PRECIP TerraClimate", unit = "[%]", scale = 4000,
         references = list(), credits = list())
  }
  local_mocked_bindings(services = function() list(region_stats = answer), .package = "monitoreo")
  region <- mo_bbox(-3.4, 37.0, -3.3, 37.1)
  x <- mo_region_stats(region, "PRECIP", "TerraClimate", "2001-01-01", "2020-12-31", metric = "sum",
                       temporal = "annual", interannual = "cv", stats = c("mean", "cv", "p90"))
  expect_equal(sent[["interannual"]], "cv")
  expect_equal(sent[["stats"]], list("mean", "cv", "p90"))  # a list, also with one statistic
  expect_equal(x$cv, 18.5)
  expect_equal(attr(x, "unit"), "[%]")
  mo_region_stats(region, "NDVI", "Modis", "2020-01-01", "2020-12-31", stats = "cv")
  expect_equal(sent[["stats"]], list("cv"))
  mo_region_stats(region, "ELEVATION", "Copernicus")
  expect_null(sent[["stats"]])  # those of the package: mean, std, cv, min, p5, p50, p95 and max
  expect_equal(sent[["interannual"]], "mean")
})

test_that("mo_image of data of Earth Engine by its ID: its name, and the arguments sent by name", {
  skip_if_no_python()
  # the spec, kind and is_static of Python, without Earth Engine; the image, its colour ramp and pixel size faked
  real <- reticulate::import("monitoreo.services", convert = TRUE)
  variables <- reticulate::import("monitoreo.variable", convert = TRUE)
  real_import <- reticulate::import
  sent <- list()
  s <- list(make_spec = real$make_spec, variable_entry = real$variable_entry, only_metric = real$only_metric,
            composite_image = function(...) {
    sent$composite_image <<- list(...)
    list("image", list(geometry = function() "geometry"))
  })
  modules <- list(
    monitoreo.maps = list(vis_params = function(...) list(min = 0, max = 1), rgb_vis = function(...) list()),
    monitoreo.variable = list(kind = variables$kind, is_static = variables$is_static, check_rgb = variables$check_rgb,
                              data_name = variables$data_name, is_categorical = variables$is_categorical,
                              native_scale = function(spec) 30),
    monitoreo.categorical = list(present = function(entry, geometry) list(12L, 13L), vis = function(entry, codes) {
      sent$classes <<- codes
      list(min = 12, max = 13, palette = list("fe0000", "cc6767"))
    }),
    monitoreo.references = list(cite = function(tool, args) {
      sent$cite <<- args
      list(references = list(), credits = list())
    }))
  local_mocked_bindings(services = function() s, .package = "monitoreo")
  local_mocked_bindings(import = function(module, ...) if (module %in% names(modules)) modules[[module]] else
    real_import(module, ...), .package = "reticulate")
  region <- mo_bbox(-3.4, 37.0, -3.3, 37.1)
  bio <- mo_image(region, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
  expect_equal(bio$name, "WORLDCLIM/V1/BIO bio01")  # a fixed image: no metric nor period
  data <- list(image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
  expect_equal(sent$composite_image[names(data)], data)
  expect_null(sent$composite_image[[2]])  # variable and sensor: None
  expect_null(sent$composite_image[[3]])
  expect_equal(sent$cite[names(data)], data)  # cited as those data
  slope <- mo_image(region, image = "ee.ImageCollection('projects/sat-io/open-datasets/FABDEM')", band = "b1",
                    terrain = "slope")
  expect_equal(slope$name, "projects/sat-io/open-datasets/FABDEM b1 slope")
  # several bands combined on each pixel: the reducer and the bands, sent as a list with band_reducer
  both <- mo_image(region, image = "WORLDCLIM/V1/BIO", band = c("bio05", "bio06"), band_reducer = "mean",
                   band_scale = 0.1, unit = "degC")
  expect_equal(both$name, "WORLDCLIM/V1/BIO mean of bio05, bio06")
  expect_equal(sent$composite_image[c("band", "band_reducer")], list(band = c("bio05", "bio06"), band_reducer = "mean"))
  pr <- mo_image(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", start = "2020-01-01",
                 end = "2020-12-31", metric = "sum", unit = "mm")
  expect_equal(pr$name, "IDAHO_EPSCOR/TERRACLIMATE pr sum 2020-01-01 2020-12-31")
  expect_equal(sent$composite_image$collection, "IDAHO_EPSCOR/TERRACLIMATE")
  # the variables of the catalog, as before; their fixed layers without metric nor period
  expect_equal(mo_image(region, "NDVI", "Modis", "2020-01-01", "2020-12-31")$name,
               "NDVI Modis median 2020-01-01 2020-12-31")
  expect_equal(mo_image(region, "ELEVATION", "Copernicus")$name, "ELEVATION Copernicus")
  # the only metric of a variable, when none is given: that of the SCF, not the median
  expect_equal(mo_image(region, "SCF", "Modis", "2020-10-01", "2021-05-31")$name,
               "SCF Modis mean 2020-10-01 2021-05-31")
  # a categorical layer: the colour of each class of those in the region, not the percentiles of its codes
  biome <- mo_image(region, "BIOME", "RESOLVE")
  expect_equal(biome$name, "BIOME RESOLVE")
  expect_equal(biome$vis$palette, list("fe0000", "cc6767"))
  expect_equal(sent$classes, list(12L, 13L))
  # the days without images of the period of a condition of where, named, as an R warning (as mo_map_layer())
  condition <- list(variable = "NDVI", sensor = "Sentinel-2", min = 0.3, period = list("2016-06-01", "2018-12-31"))
  expect_warning(x <- mo_image(region, "NDVI", "Landsat", "2018-01-01", "2020-12-31", where = list(condition)),
                 "where, the condition on NDVI (Sentinel-2): The images of COPERNICUS/S2_SR_HARMONIZED", fixed = TRUE)
  expect_equal(x$name, "NDVI Landsat median 2018-01-01 2020-12-31")
})

test_that("data of Earth Engine by its ID: clear errors before Earth Engine", {
  skip_if_no_python()
  region <- mo_bbox(-3.4, 37.0, -3.3, 37.1)
  bio <- "WORLDCLIM/V1/BIO"
  terraclimate <- "IDAHO_EPSCOR/TERRACLIMATE"
  # a fixed image has no dates: maps and their statistics, but no series, trends or comparisons
  expect_error(mo_time_series(region, image = bio, band = "bio01", start = "2020-01-01", end = "2020-12-31"),
               "given as a fixed image, without dates")
  expect_error(mo_trend_table(region, image = bio, band = "bio01", start = "2001-01-01", end = "2020-12-31"),
               "without dates")
  expect_error(mo_compare_series(region, image = bio, band = "bio01", start = "1991-01-01", end = "2000-12-31",
                                 other_start = "2011-01-01", other_end = "2020-12-31"), "without dates")
  expect_error(mo_map_layer(region, collection = terraclimate, band = "pr", start = "2020-01-01", end = "2020-12-31",
                            unit = "mm/día"), "UDUNITS")
  # the slope and the aspect are in degrees, whatever the unit of the band (the m of a DEM, that mo_asset() gives in its
  # arguments): another unit is refused, before Earth Engine
  expect_error(mo_map_layer(region, image = "USGS/SRTMGL1_003", band = "elevation", unit = "m", terrain = "slope"),
               "the slope of USGS/SRTMGL1_003 is in degrees", fixed = TRUE)
  # only the variables of the catalog have a true colour
  expect_error(mo_image(region, collection = terraclimate, band = "pr", start = "2020-01-01", end = "2020-12-31",
                        rgb = TRUE), "only the variables of the catalog")
})

test_that("burn severity with the RdNBR: its arguments reach the services, its classes and statistics come back", {
  args <- formals(mo_burn_severity)
  expect_true(all(c("index", "collection") %in% names(args)))
  expect_equal(args$index, "dNBR")  # as before
  expect_null(args$collection)
  sent <- NULL
  cls <- function(c, label, low, high, ha) list(region = "fire", class = c, label = label, rdnbr_min = low,
                                                rdnbr_max = high, ha = ha)
  answer <- list(
    index = "RdNBR",
    classes = list(cls(0L, "Unchanged", NULL, 0.069, 10), cls(1L, "Low severity", 0.069, 0.316, 5),
                   cls(2L, "Moderate severity", 0.316, 0.641, 4), cls(3L, "High severity", 0.641, NULL, 1)),
    burned_ha = list(fire = 10),
    stats = list(list(region = "fire", mean = 0.21, median = 0.18, p10 = -0.02, p90 = 0.55, min = -0.3, max = 1.1,
                      ha = 20)),
    title = "Burn severity (RdNBR, Miller & Thode 2007) Modis (median) | before 2022-06-01 / 2022-08-31, after ...",
    file = "rdnbr.tif", readme = "rdnbr.README.md",
    references = list(list(text = "Miller, J. D., & Thode, A. E. (2007). https://doi.org/10.1016/j.rse.2006.12.006")),
    credits = list())
  legend_of <- NULL
  local_mocked_bindings(services = function() list(burn_severity = function(...) {
    sent <<- list(...)
    answer
  }), burn_legend = function(index) {
    legend_of <<- index
    data.frame(value = 0:3, label = c("Unchanged", "Low severity", "Moderate severity", "High severity"))
  }, .package = "monitoreo")
  region <- mo_bbox(-3.0, 36.9, -2.9, 37.0)
  x <- mo_burn_severity(region, "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31", sensor = "Modis",
                        index = "RdNBR", collection = "MODIS/061/MYD09GA")
  expect_equal(unname(sent[1:7]), list(region, "Modis", "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31",
                                       "median"))
  expect_equal(sent$index, "RdNBR")
  expect_equal(sent$collection, "MODIS/061/MYD09GA")
  expect_equal(names(x), c("region", "class", "label", "rdnbr_min", "rdnbr_max", "ha"))  # the classes
  expect_equal(x$label, c("Unchanged", "Low severity", "Moderate severity", "High severity"))
  expect_equal(x$rdnbr_min, c(NA, 0.069, 0.316, 0.641))
  expect_equal(attr(x, "burned_ha"), c(fire = 10))
  expect_equal(attr(x, "stats")$median, 0.18)  # and the statistics of the RdNBR
  expect_equal(legend_of, "RdNBR")
  expect_equal(nrow(attr(x, "legend")), 4)
  expect_match(attr(x, "title"), "RdNBR, Miller & Thode 2007", fixed = TRUE)
  expect_equal(attr(x, "file"), "rdnbr.tif")
  expect_match(attr(x, "references"), "10.1016/j.rse.2006.12.006", fixed = TRUE)
  # the dNBR and the RBR as before: no collection sent unless given, the RBR without classes, legend or stats
  answer <- list(index = "RBR", stats = answer$stats, title = "Relativized Burn Ratio (RBR)", references = list(),
                 credits = list())
  legend_of <- NULL
  rbr <- mo_burn_severity(region, "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31", index = "RBR")
  expect_null(sent$collection)
  expect_equal(sent[[2]], "Sentinel-2")
  expect_equal(names(rbr), c("region", "mean", "median", "p10", "p90", "min", "max", "ha"))
  expect_null(attr(rbr, "stats"))
  expect_null(attr(rbr, "legend"))
  expect_null(attr(rbr, "burned_ha"))
  expect_null(legend_of)
})

test_that("burn severity with the perimeter: its arguments reach the services, its polygons come back", {
  args <- formals(mo_burn_severity)
  expect_true(all(c("perimeter", "burned_min", "min_ha") %in% names(args)))
  expect_null(args$perimeter)  # as before: no perimeter unless asked for
  sent <- NULL
  answer <- list(index = "dNBR", classes = list(list(region = "fire", class = 1L, label = "Low severity",
                                                      dnbr_min = 0.1, dnbr_max = 0.27, ha = 5)),
                 burned_ha = list(fire = 5), title = "Burn severity (dNBR, USGS)", perimeter = "fire.gpkg",
                 perimeter_ha = list(fire = 4.5), perimeter_patches = list(fire = 2L), burned_min = 0.27,
                 min_ha = 2, references = list(), credits = list())
  local_mocked_bindings(services = function() list(burn_severity = function(...) {
    sent <<- list(...)
    answer
  }), burn_legend = function(index) data.frame(value = 1L, label = "Low severity"), .package = "monitoreo")
  x <- mo_burn_severity(mo_bbox(-3.0, 36.9, -2.9, 37.0), "2022-06-01", "2022-08-31", "2022-10-01", "2022-11-30",
                        perimeter = "fire.gpkg", burned_min = 0.27, min_ha = 2)
  expect_equal(sent$perimeter, "fire.gpkg")
  expect_equal(sent$burned_min, 0.27)
  expect_equal(sent$min_ha, 2)
  expect_equal(attr(x, "perimeter"), "fire.gpkg")
  expect_equal(attr(x, "perimeter_ha"), c(fire = 4.5))
  expect_equal(attr(x, "perimeter_patches"), c(fire = 2L))
  expect_equal(attr(x, "burned_min"), 0.27)
  # without it, nothing about it
  answer[c("perimeter", "perimeter_ha", "perimeter_patches", "burned_min", "min_ha")] <- NULL
  y <- mo_burn_severity(mo_bbox(-3.0, 36.9, -2.9, 37.0), "2022-06-01", "2022-08-31", "2022-10-01", "2022-11-30")
  expect_null(sent$perimeter)
  expect_null(attr(y, "perimeter"))
})

test_that("the animation of a variable: its arguments reach the services, its frames come back", {
  sent <- NULL
  answer <- list(file = "ndvi.gif", gif = "ndvi.gif", n_frames = 2L, step = "annual",
                 frames = list(list(date = "2020-01-01", end = "2021-01-01", label = "2020", images = 12L),
                               list(date = "2021-01-01", end = "2022-01-01", label = "2021", images = 0L)),
                 references = list(), credits = list())
  local_mocked_bindings(services = function() list(timelapse = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  x <- mo_timelapse(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDVI", "Sentinel-2", "2020-01-01", "2021-12-31",
                    "ndvi.gif", step = "annual", fps = 3, dimensions = 400)
  expect_equal(sent$fps, 3)
  expect_identical(sent$dimensions, 400L)
  expect_equal(sent$path, "ndvi.gif")
  expect_equal(x$n_frames, 2L)
  expect_equal(x$frames[[2]]$images, 0L)
  expect_error(mo_timelapse(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDVI", start = "2020-01-01", end = "2021-12-31",
                            path = "ndvi.gif"), "sensor")
})

test_that("the colour range of the maps: percentiles, vmin, vmax and same_colours reach the services", {
  calls <- list()
  answer <- function(tool) function(...) {
    calls[[tool]] <<- list(...)
    list(min = 0.1, max = 0.9, stretch = list(method = "percentiles", percentiles = list(5, 95),
                                               text = "stretched between the percentiles 5 and 95"),
         references = list(), credits = list())
  }
  tools <- c("map_layer", "map_figure", "rgb_map", "trend_map", "compare_map", "download_image", "download_rgb",
             "download_comparison", "timelapse")
  local_mocked_bindings(services = function() stats::setNames(lapply(tools, answer), tools), .package = "monitoreo")
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  p <- c(5, 95)
  x <- mo_map_layer(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", percentiles = p)
  expect_equal(x$stretch$text, "stretched between the percentiles 5 and 95")
  mo_map_figure(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", "ndvi.pdf", percentiles = p)
  mo_rgb_map(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", percentiles = p)
  mo_trend_map(region, "NDVI", "Modis", "2001-01-01", "2020-12-31", percentiles = p, vmin = -0.01, vmax = 0.01)
  mo_compare_map(region, "NDVI", "Sentinel-2", "2018-01-01", "2021-12-31", "2023-01-01", "2023-12-31",
                 percentiles = p, vmax = 0.2)
  mo_download_image(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", "ndvi.tif", percentiles = p,
                    vmin = 0, vmax = 0.8)
  mo_download_rgb(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", "rgb.tif", percentiles = p)
  mo_download_comparison(region, "NDVI", "Sentinel-2", "2018-01-01", "2021-12-31", "2023-01-01", "2023-12-31",
                         "difference.tif", percentiles = p)
  mo_timelapse(region, "NDVI", "Sentinel-2", "2020-01-01", "2021-12-31", "ndvi.gif", percentiles = p,
               same_colours = TRUE)
  expect_setequal(names(calls), tools)
  for (tool in tools) expect_equal(calls[[tool]]$percentiles, list(5, 95), info = tool)  # a list: a Python list
  expect_equal(c(calls$download_image$vmin, calls$download_image$vmax), c(0, 0.8))
  expect_equal(c(calls$trend_map$vmin, calls$trend_map$vmax), c(-0.01, 0.01))
  expect_equal(calls$compare_map$vmax, 0.2)
  expect_true(calls$timelapse$same_colours)
  # by default, none: the percentiles 1 and 99 of the package, every frame of an animation with the same colours
  mo_map_layer(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31")
  mo_timelapse(region, "NDVI", "Sentinel-2", "2020-01-01", "2021-12-31", "ndvi.gif")
  expect_null(calls$map_layer$percentiles)
  expect_null(calls$timelapse$percentiles)
  expect_true(calls$timelapse$same_colours)
  mo_timelapse(region, "NDVI", "Sentinel-2", "2020-01-01", "2021-12-31", "ndvi.gif", same_colours = FALSE)
  expect_false(calls$timelapse$same_colours)  # each frame its own
  # two numbers 0 <= low < high <= 100, before Earth Engine
  for (bad in list(99, c(99, 1), c(-1, 50), c(1, 101), c("a", "b"), c(1, 2, 3))) {
    expect_error(mo_map_layer(region, "NDVI", "Sentinel-2", "2023-06-01", "2023-08-31", percentiles = bad),
                 "percentiles must be two numbers")
  }
})

test_that("the area of each class: its arguments reach the services, a data.frame comes back", {
  sent <- NULL
  answer <- list(mode = "landcover", title = "Area of each class of CORINE Land Cover 2018", unit = "", scale = 100,
                 rows = list(list(region = "park", map = "CORINE Land Cover", year = 2018L, class = 311L,
                                  label = "311 Broad-leaved forest", landcover = "trees", ha = 120.5, percent = 60),
                             list(region = "park", map = "CORINE Land Cover", year = 2018L, class = 321L,
                                  label = "321 Natural grasslands", landcover = "grassland", ha = 80.3, percent = 40)),
                 by_landcover = list(list(region = "park", landcover = "trees", label = "Trees", ha = 120.5,
                                          percent = 60)),
                 references = list(), credits = list())
  local_mocked_bindings(services = function() list(area_by_class = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  x <- mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), landcover = "CORINE", year = 2018)
  expect_identical(sent[[12]], 2018L)  # year
  expect_equal(nrow(x), 2)
  expect_equal(x$ha, c(120.5, 80.3))
  expect_equal(attr(x, "mode"), "landcover")
  expect_equal(nrow(attr(x, "by_landcover")), 1)
  mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), "ELEVATION", "Copernicus", breaks = c(1500, 2000))
  expect_equal(sent[[13]], list(1500, 2000))  # breaks
  # the classes of a categorical layer: the ecoregions with their biome, and the hectares of each biome
  answer <- list(mode = "classes", title = "Area of each class of ECOREGION RESOLVE", unit = "", scale = 1000,
                 rows = list(list(region = "park", class = 805L, label = "805 Southwest Iberian ...", group = 12L,
                                  group_label = "12 Mediterranean Forests, Woodlands & Scrub", ha = 100, percent = 100)),
                 by_group = list(list(region = "park", group = 12L, label = "12 Mediterranean Forests, Woodlands & Scrub",
                                      ha = 100, percent = 100)), references = list(), credits = list())
  x <- mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), "ECOREGION", "RESOLVE")
  expect_null(sent[[13]])  # no breaks
  expect_equal(attr(x, "mode"), "classes")
  expect_equal(attr(x, "by_group")$group, 12L)
  expect_error(mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDVI", trend = TRUE), "sensor")
})

test_that("the gradients: the zones of region_stats and the profile along a line reach the services", {
  sent <- NULL
  local_mocked_bindings(services = function() list(
    region_stats = function(...) {
      sent <<- list(...)
      list(rows = list(list(region = "park", zone = 0L, zone_label = "below 1500 m", p50 = 0.4, n_pixels = 10L)),
           title = "NDVI", unit = "", scale = 250, references = list(), credits = list())
    },
    transect = function(...) {
      sent <<- list(...)
      list(rows = list(list(distance_m = 500, value = 43.6, elevation = 684, lon = -3.59, lat = 37.15)),
           title = "LST", unit = "[°C]", length_m = 1000, spacing = 1000, references = list(), credits = list())
    }), .package = "monitoreo")
  x <- mo_region_stats(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDVI", "Modis", "2023-06-01", "2023-08-31",
                       zones = list(variable = "ELEVATION", sensor = "Copernicus", breaks = c(1500, 2000)))
  expect_equal(sent$zones$breaks, list(1500, 2000))
  expect_equal(x$zone_label, "below 1500 m")
  p <- mo_transect(rbind(c(-3.60, 37.15), c(-3.39, 37.06)), "LST", "Modis", "2023-07-01", "2023-08-31")
  expect_equal(sent[[1]], list(c(-3.60, 37.15), c(-3.39, 37.06)))
  expect_equal(p$elevation, 684)
  expect_equal(attr(p, "length_m"), 1000)
})

test_that("the figure of a map: its arguments reach the services", {
  sent <- NULL
  local_mocked_bindings(services = function() list(map_figure = function(...) {
    sent <<- list(...)
    list(file = "ndvi.pdf", min = 0.2, max = 0.7, references = list(), credits = list())
  }), .package = "monitoreo")
  x <- mo_map_figure(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDVI", "Modis", "2023-06-01", "2023-08-31", "ndvi.pdf",
                     dpi = 150)
  expect_equal(sent$path, "ndvi.pdf")
  expect_identical(sent$dpi, 150L)
  expect_equal(x$file, "ndvi.pdf")
})

test_that("the search of the Earth Engine data catalog, without Earth Engine", {
  skip_if_no_python()
  x <- mo_find_datasets("snow cover", limit = 3)
  expect_equal(x$id[1], "MODIS/061/MOD10A1")
  expect_true(all(c("title", "type", "start", "page") %in% names(x)))
  expect_type(x$keywords, "character")
  # the images (fixed layers) whatever the dates; the collections that go on, without end
  x <- mo_find_datasets("worldclim", start = "2020-01-01", end = "2021-12-31")
  expect_true("WORLDCLIM/V1/BIO" %in% x$id)
  x <- mo_find_datasets("sentinel-2 surface reflectance", limit = 5)  # all of them go on
  expect_true("end" %in% names(x) && is.na(x$end[x$id == "NASA/HLS/HLSS30/v002"]))
})

test_that("the time series by day of the year: doy reaches the services, mo_plot draws a line per year", {
  sent <- NULL
  rows <- list()
  for (g in c("park", "buffer")) for (y in 2023:2024) for (d in c(1, 182)) {
    date <- format(as.Date(sprintf("%d-01-01", y)) + d - 1)
    rows[[length(rows) + 1]] <- list(region = g, date = date, value = d / 100 + (y - 2023), n_pixels = 4L,
                                     n_images = 1L, year = y, doy = as.integer(format(as.Date(date), "%j")))
  }
  local_mocked_bindings(services = function() list(time_series = function(...) {
    sent <<- list(...)
    list(rows = rows, title = "16-day NDSI (MODIS), mean | by day of the year", unit = "1", ylabel = "NDSI",
         scale = 500, references = list(), credits = list())
  }), .package = "monitoreo")
  ts <- mo_time_series(mo_bbox(-3.45, 37.02, -3.30, 37.12), "NDSI", "Modis", "2023-01-01", "2024-12-31",
                       step = "16-day", doy = TRUE)
  expect_true(sent$doy)
  expect_equal(ts$doy[1:2], c(1, 182))
  skip_if_not_installed("ggplot2")
  p <- mo_plot(ts)
  expect_s3_class(p, "ggplot")
  expect_equal(rlang::as_label(p$mapping$x), "doy")  # over the days of the year, not over the dates
  expect_equal(rlang::as_label(p$mapping$colour), "year")
  expect_s3_class(p$facet, "FacetWrap")  # a panel per region
  expect_equal(rlang::as_label(mo_plot(ts[ts$region == "park", ])$mapping$x), "doy")
  # with base graphics (without ggplot2): a line per year too
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_identical(base(ts), ts)
})

test_that("the snow cover days: mo_plot draws a bar per day with images, those of the regions side by side", {
  rows <- list()
  for (g in c("lake", "park")) for (d in c("2022-02-01", "2022-02-02", "2022-02-07")) {
    rows[[length(rows) + 1]] <- list(region = g, date = d, value = if (d == "2022-02-02" && g == "lake") NULL else
                                       0.5 + (g == "park") / 4, n_pixels = 40L, n_images = 1L)
  }
  local_mocked_bindings(services = function() list(time_series = function(...) {
    list(rows = rows, title = "Daily SCD (MODIS), days", unit = "[days]", ylabel = "Snow Cover Days (SCD) [days]",
         scale = 500, bars = TRUE, references = list(), credits = list())
  }), .package = "monitoreo")
  ts <- mo_time_series(mo_bbox(-3.40, 37.03, -3.33, 37.07), "SCD", "Modis", "2022-02-01", "2022-02-07",
                       step = "daily", metric = "days")
  expect_true(attr(ts, "bars"))
  skip_if_not_installed("ggplot2")
  p <- mo_plot(ts)
  expect_s3_class(p, "ggplot")
  expect_s3_class(p$layers[[1]]$geom, "GeomCol")  # bars, not lines
  expect_equal(rlang::as_label(p$mapping$fill), "region")
  expect_equal(nrow(p$data), 5)  # no bar where a day has no value
  expect_equal(p$layers[[1]]$aes_params$width, 0.8)  # 80 % of the shortest gap between two days
  # with base graphics (without ggplot2): bars too
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_equal(nrow(base(ts)), 5)
})

test_that("the trends: mo_plot draws the years and the line of Sen of each part and region, as Python", {
  # Sen's line of 2000-2009 of a series without its first year: its slope 0.01, 0.3 + 0.01 in 2001
  answer <- function(regions = "park", parts = 0L, season = NULL) {
    each <- expand.grid(year = 2000:2009, region = regions, part = parts, stringsAsFactors = FALSE)
    yearly <- lapply(seq_len(nrow(each)), function(i) {
      y <- each$year[i]
      list(region = each$region[i], part = each$part[i], year = y, value = if (y == 2000) NULL else 0.3 + 0.01 * (y - 2000),
           coverage = if (y == 2005) 0.3 else 1, n_pixels = 10L, n_images = 3L)
    })
    each <- unique(each[c("region", "part")])
    rows <- lapply(seq_len(nrow(each)), function(i) {
      list(region = each$region[i], part = each$part[i], key = "k", label = if (each$part[i] == 0) "year" else month.abb[each$part[i]],
           n = 9L, tau = 1, z = 3.6, p_value = 0.0003, significant = TRUE, slope = 0.01, intercept = 0.3,
           first_year = 2001L, last_year = 2009L, n_ratio = NULL, r1 = NULL, p_ar1 = 0.09, phi = 0.5)
    })
    list(rows = rows, yearly = yearly, title = "Trends of ALBEDO", unit = "1", ylabel = "Albedo", scale = 30, season = season,
         data_source = "LANDSAT", references = list(), credits = list())
  }
  trend <- function(...) {
    given <- answer(...)
    local_mocked_bindings(services = function() list(trend_table = function(...) given), .package = "monitoreo")
    mo_trend_table(mo_bbox(-2.9, 36.7, -2.7, 36.8), "ALBEDO", "Landsat", "2000-01-01", "2009-12-31")
  }
  one <- trend()
  months <- trend(c("greenhouses", "Tabernas"), 6:7)
  winters <- trend(season = c("12-01", "02-28"))
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  year <- trend(parts = 1:12)
  many <- trend(paste("zone", 1:5), 6:7)  # its legend, out of the axes
  for (x in list(one, months, winters, year, many)) expect_identical(base(x), x)
  expect_equal(graphics::par("omi"), rep(0, 4))  # as it was
  # the differences between a place and its control, and the zones too small to be compared
  given <- c(answer(c("affected", "control")), list(
    region_differences = list(list(region = "affected", other_region = "control", slope = -0.0002, p_adjusted = 0.03, p_ar1_adjusted = 0.14)),
    regions_note = "The trend may differ", small_zones = list(list(region = "park", zone_label = "Water", zone_ha = 1.1, compared = FALSE))))
  local_mocked_bindings(services = function() list(trend_table = function(...) given), .package = "monitoreo")
  pair <- mo_trend_table(mo_bbox(-2.9, 36.7, -2.7, 36.8), "ALBEDO", "Landsat", "2000-01-01", "2009-12-31")
  expect_equal(attr(pair, "region_differences")$other_region, "control")
  expect_equal(attr(pair, "regions_note"), "The trend may differ")
  expect_equal(attr(pair, "small_zones")$zone_ha, 1.1)
  # a trend that stopped in 2005: the line of each part of the period too
  stopped <- one
  stopped[c("change_year", "slope_until", "value_until", "slope_since", "value_since")] <- list(2005, 0.02, 0.36, 0, 0.35)
  expect_identical(base(stopped), stopped)
  # without its yearly values, or a table that mo_plot does not draw: a clear error at once, not when it is drawn
  lost <- one
  attr(lost, "yearly") <- NULL
  expect_error(mo_plot(lost), "chart = ")
  expect_error(mo_plot(data.frame(region = "park", difference = 1)), "chart = ")
  skip_if_not_installed("ggplot2")
  built <- function(x) ggplot2::ggplot_build(mo_plot(x))
  p <- built(one)
  expect_equal(nrow(p$data[[1]]), 9)
  expect_equal(unlist(p$data[[2]][c("x", "xend", "y", "yend")], use.names = FALSE), c(2001, 2009, 0.31, 0.39))
  expect_equal(p$data[[3]]$x, 2005)  # hollow
  q <- built(stopped)$data
  expect_length(q, length(p$data) + 1)
  expect_equal(unlist(q[[length(q)]][c("x", "xend", "y", "yend")], use.names = FALSE), c(2001, 2005, 2005, 2009, 0.28, 0.35, 0.36, 0.35))
  expect_equal(as.character(p$layout$layout$panel), "year  +0.01/year, p=0.0003")
  expect_equal(nrow(built(months)$layout$layout), 2)  # a panel per month
  # twelve narrow panels: the slope and the p below the month, where they fit
  expect_equal(as.character(built(year)$layout$layout$panel)[1], "Jan\n+0.01/year, p=0.0003")
  expect_equal(nrow(built(months)$data[[2]]), 4)  # and a line per region in each one
  expect_equal(nrow(built(months[months$region == "Tabernas", ])$data[[2]]), 2)
  expect_true("2000-01" %in% built(winters)$layout$panel_params[[1]]$x$get_labels() ||
                "2002-03" %in% built(winters)$layout$panel_params[[1]]$x$get_labels())
})

test_that("a season that crosses the new year: mo_plot names it by its two years, the table keeps the date", {
  answer <- function(season) list(
    rows = lapply(1999:2003, function(y) list(region = "park", date = paste0(y, "-10-01"), value = 150 + y %% 7,
                                              n_pixels = 756L, n_images = 270L)),
    title = "SCD", unit = "[days]", ylabel = "SCD [days]", scale = 500, bars = TRUE, step = "annual", season = season,
    references = list(), credits = list())
  series <- function(season) {
    local_mocked_bindings(services = function() list(time_series = function(...) answer(season)), .package = "monitoreo")
    mo_time_series(mo_bbox(0.9, 42.5, 1.1, 42.6), "SCD", "Modis", "1999-10-01", "2004-06-30", step = "annual",
                   season = season)
  }
  snow <- series(c("10-01", "06-30"))
  expect_equal(format(snow$date[1]), "1999-10-01")
  expect_null(attr(series(c("06-01", "09-30")), "season"))  # inside a year: as before
  skip_if_not_installed("ggplot2")
  axis <- ggplot2::ggplot_build(mo_plot(snow))$layout$panel_params[[1]]$x
  expect_equal(axis$get_labels(), c("1999-00", "2000-01", "2001-02", "2002-03", "2003-04"))
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_equal(nrow(base(snow)), 5)
})

test_that("an annual series: the label of each year is under its point, not on 1 January", {
  answer <- list(
    rows = lapply(2017:2026, function(y) list(region = "lagoon", date = paste0(y, "-07-01"), value = (y %% 4) / 100,
                                              n_pixels = 756L, n_images = 20L)),
    title = "NDCI", unit = "[unitless]", ylabel = "NDCI", scale = 20, bars = FALSE, step = "annual",
    season = c("07-01", "10-31"), references = list(), credits = list())
  local_mocked_bindings(services = function() list(time_series = function(...) answer), .package = "monitoreo")
  ts <- mo_time_series(mo_bbox(-0.9, 37.6, -0.7, 37.8), "NDCI", "Sentinel-2", "2017-07-01", "2026-10-31",
                       step = "annual", season = c("07-01", "10-31"))
  expect_equal(attr(ts, "step"), "annual")
  expect_equal(season_breaks(ts$date), as.Date(paste0(2017:2026, "-07-01")))
  skip_if_not_installed("ggplot2")
  axis <- ggplot2::ggplot_build(mo_plot(ts))$layout$panel_params[[1]]$x
  expect_equal(axis$get_labels(), as.character(2017:2026))
  expect_equal(as.Date(axis$get_breaks()), as.Date(paste0(2017:2026, "-07-01")))
  attr(ts, "step") <- "monthly"  # the others keep the axis of dates
  expect_null(axis_season(ts))
  attr(ts, "step") <- "annual"
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_equal(nrow(base(ts)), 10)
})

test_that("the seasonal profile by day of the year: its options reach the services, mo_plot draws two y axes", {
  sent <- NULL
  vars <- c("NDVI Landsat", "SCF Landsat")
  starts <- c(1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335)
  profile <- list()
  for (g in c("buffer", "park")) for (v in vars) for (m in 1:12) {
    winter <- cos(2 * pi * (m - 1) / 12)
    value <- if (m == 12) NULL else if (v == vars[1]) 0.3 - winter / 4 else max(0, 80 * winter)
    profile[[length(profile) + 1]] <- list(region = g, variable = v, part = as.character(m), doy = starts[m],
                                           label = month.abb[m], value = value, n_years = if (m == 12) 0L else 3L)
  }
  yearly <- lapply(vars, function(v) list(region = "buffer", date = "2021-01-01", value = 0.05, n_pixels = 5L,
                                          n_images = 1L, year = 2021L, doy = 1L, variable = v))
  # what Python returns (its tuples and dictionaries as lists): the NDVI in the range given (-1 to 1), the SCF (in %)
  # from the data
  answer <- list(rows = yearly, profile = profile, variables = as.list(vars),
                 units = stats::setNames(list("[unitless]", "[%]"), vars), scales = stats::setNames(list(30, 30), vars),
                 interannual = "p25", unit = "[unitless]", ylabel = "[unitless]",
                 other_ylabel = "Snow Cover Frequency (SCF) [%]", ylim = list(-1, 1), other_ylim = NULL,
                 title = paste("NDVI Landsat and SCF Landsat | 2021-01-01 / 2023-12-31 | monthly mean, spatial mean |",
                               "p25 of the years by day of the year"), scale = 30, csv = "profile.csv",
                 references = list(list(text = "Tucker, C. J. (1979). Red and photographic infrared.")),
                 credits = list("Landsat imagery courtesy of the U.S. Geological Survey"))
  local_mocked_bindings(services = function() list(time_series = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  p <- mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2023-12-31", doy = TRUE, interannual = "p25",
                      other_variable = "SCF", ylim = c(-1, 1))
  expect_true(sent$doy)
  expect_equal(sent[c("interannual", "other_variable", "ylim")],
               list(interannual = "p25", other_variable = "SCF", ylim = list(-1, 1)))  # two numbers, a list
  expect_true(all(c("other_sensor", "other_ylim") %in% names(sent)))  # sent by name, NULL: those of Python
  expect_null(sent$other_sensor)
  expect_null(sent$other_ylim)
  # the profile is the data.frame, the values of each year an attribute
  expect_equal(names(p), c("region", "variable", "part", "doy", "label", "value", "n_years"))
  expect_equal(nrow(p), 48)
  expect_equal(p$part[1:12], as.character(1:12))
  expect_equal(p$label[1:12], month.abb)
  expect_true(is.na(p$value[12]) && p$n_years[12] == 0)  # a step without a value in any year, kept
  expect_equal(attr(p, "variables"), vars)
  expect_equal(attr(p, "units"), c("NDVI Landsat" = "[unitless]", "SCF Landsat" = "[%]"))
  expect_equal(attr(p, "scales"), c("NDVI Landsat" = 30, "SCF Landsat" = 30))
  expect_equal(attr(p, "interannual"), "p25")
  expect_equal(attr(p, "ylim"), c(-1, 1))
  expect_null(attr(p, "other_ylim"))  # from the data
  expect_equal(attr(p, "other_ylabel"), "Snow Cover Frequency (SCF) [%]")
  expect_equal(attr(p, "csv"), "profile.csv")
  expect_equal(attr(p, "rows")$variable, vars)
  expect_s3_class(attr(p, "rows")$date, "Date")
  expect_match(capture.output(mo_references(p))[1], "^Tucker")
  # a line per year with a range of the y axis: sent as two numbers, kept for mo_plot
  answer <- list(rows = lapply(2021:2022, function(y) list(region = "park", date = sprintf("%d-07-01", y),
                                                            value = 0.4, n_pixels = 5L, n_images = 1L, year = y,
                                                            doy = 182L)),
                 title = "Monthly NDVI (Landsat), mean | by day of the year", unit = "[unitless]",
                 ylabel = "[unitless]", ylim = list(0, 1), scale = 30, references = list(), credits = list())
  ts <- mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2022-12-31", doy = TRUE, ylim = c(0, 1))
  expect_equal(sent$ylim, list(0, 1))
  expect_null(sent$interannual)
  expect_equal(names(ts), c("region", "date", "value", "n_pixels", "n_images", "year", "doy"))
  expect_equal(attr(ts, "ylim"), c(0, 1))
  expect_null(attr(ts, "variables"))
  # a range that is not two numbers, or data of Earth Engine on the right axis: an error of R, before Python
  sent <- NULL
  expect_error(mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2022-12-31", doy = TRUE, ylim = 1),
               "ylim: give two numbers, the lowest and the highest value of the y axis, e.g. c(-1, 1)", fixed = TRUE)
  expect_error(mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2022-12-31", doy = TRUE,
                              other_variable = "SCF", other_ylim = c("0", "100")), "^other_ylim: give two numbers")
  expect_error(mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2022-12-31", doy = TRUE,
                              other_ylim = c(0, NA)), "^other_ylim: give two numbers")
  expect_error(mo_time_series(region, "NDVI", "Landsat", "2021-01-01", "2022-12-31", doy = TRUE,
                              other_variable = "MODIS/061/MOD13Q1"),
               paste("other_variable MODIS/061/MOD13Q1: the variable of the right axis is a variable of the catalog",
                     "of MonitorEO (e.g. NDVI, see mo_variables()), not data of Earth Engine by its ID"), fixed = TRUE)
  expect_null(sent)
  skip_if_not_installed("ggplot2")
  g <- mo_plot(p)
  expect_s3_class(g, "ggplot")
  expect_equal(rlang::as_label(g$mapping$x), "doy")  # over the days of the year
  expect_equal(rlang::as_label(g$mapping$colour), "variable")  # a line per variable
  expect_equal(g$coordinates$limits$y, c(-1, 1))  # the left axis: the NDVI from -1 to 1
  # the right axis, the SCF from the data (0 to 80) with a margin of 5 %: its values drawn with the linear transform
  # from its range to that of the left axis, and its axis (sec_axis) back
  scf <- g$data[g$data$variable == vars[2], ]
  expect_equal(scf$plotted, -1 + (scf$value + 4) * 2 / 88)
  y <- g$scales$get_scales("y")
  expect_s3_class(y$secondary.axis, "AxisSecondary")
  expect_equal(y$secondary.axis$trans(c(-1, 0, 1)), c(-4, 40, 84))
  expect_equal(y$secondary.axis$name, "Snow Cover Frequency (SCF) [%]")
  expect_equal(y$name, "[unitless]")
  expect_equal(unname(g$scales$get_scales("colour")$palette(2)), c("#1f77b4", "#d62728"))  # left, right
  # a line at 0 of each axis: that of the right one, dotted, where its 0 is on the left one
  zeros <- Filter(function(l) inherits(l$geom, "GeomHline"), g$layers)
  expect_equal(unname(vapply(zeros, function(l) l$data$yintercept, 0)), c(0, -1 + 4 * 2 / 88))
  expect_s3_class(g$facet, "FacetWrap")  # a panel per region
  # the rows of one variable: one axis, with its own range and title, in the colour of its line
  right <- mo_plot(p[p$variable == vars[2], ])
  expect_equal(right$coordinates$limits$y, c(-4, 84))
  expect_false(inherits(right$scales$get_scales("y")$secondary.axis, "AxisSecondary"))
  expect_equal(right$scales$get_scales("y")$name, "Snow Cover Frequency (SCF) [%]")
  expect_equal(unname(right$scales$get_scales("colour")$palette(1)), "#d62728")
  # a part of it (subset()) keeps its attributes: the titles and the ranges of its axes
  part <- mo_plot(subset(p, region == "park"))
  expect_equal(part$scales$get_scales("y")$secondary.axis$name, "Snow Cover Frequency (SCF) [%]")
  expect_equal(part$coordinates$limits$y, c(-1, 1))
  # without the attributes (data.frame()): the variables of the rows, their names as titles, the ranges from the data
  bare <- mo_plot(data.frame(subset(p, region == "park")))
  expect_equal(bare$scales$get_scales("y")$secondary.axis$name, vars[2])
  expect_equal(bare$coordinates$limits$y, c(0.05, 0.55) + c(-1, 1) * 0.025)
  # a line per year in the range that was given
  expect_equal(mo_plot(ts)$coordinates$limits$y, c(0, 1))
  # with base graphics (without ggplot2): the right axis drawn last, on its own scale
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_identical(base(p), p)
  expect_equal(graphics::par("usr"), c(1, 366, -4, 84))
  expect_identical(base(p[p$variable == vars[1], ]), p[p$variable == vars[1], ])
  expect_equal(graphics::par("usr"), c(1, 366, -1, 1))
  expect_identical(base(ts), ts)
  expect_equal(graphics::par("usr")[3:4], c(0, 1))
})

test_that("the seasonal profile of two indices from Python, without Earth Engine: each axis from its values", {
  skip_if_no_python()
  # the series of each variable from a fake timeseries.series (the NDSI in winter, the NDVI in summer, nothing in
  # February 2022), and the region not computed, as in tests/test_doy_profile.py; restored at the end
  reticulate::py_run_string(paste(sep = "\n",
    "import datetime as _mo_dt, math as _mo_math",
    "from monitoreo import services as _mo_services, timeseries as _mo_timeseries",
    "_mo_saved = (_mo_services.areas.region, _mo_timeseries.series)",
    "def _mo_series(spec, regions, step='monthly', metric='mean', stat='mean', scale=None, progress=None, steps=None, **kwargs):",
    "    rows = []",
    "    for a, _ in _mo_timeseries.bins(spec, step):",
    "        d = _mo_dt.date.fromisoformat(a)",
    "        winter = _mo_math.cos(2 * _mo_math.pi * (d.month - 1) / 12)",
    "        v = {'NDSI': winter / 2, 'NDVI': 0.3 - winter / 4}[spec['index']] + (d.year - 2021) / 100",
    "        rows += [{'region': g, 'date': a, 'value': None if a.startswith('2022-02') else v, 'n_pixels': 5,",
    "                  'n_images': 1} for g in ('park', 'buffer')]",
    "    return sorted(rows, key=lambda r: (r['region'], r['date'])), scale or 10.0",
    "def _mo_fail(region):",
    "    raise RuntimeError('computed before checking the call')",
    "def _mo_restore():",
    "    _mo_services.areas.region, _mo_timeseries.series = _mo_saved",
    "_mo_services.areas.region = lambda region: 'regions'",
    "_mo_timeseries.series = _mo_series"))
  on.exit(reticulate::py_run_string("_mo_restore()"), add = TRUE)
  csv <- tempfile(fileext = ".csv")
  p <- mo_time_series(mo_bbox(-3.62, 36.86, -3.50, 36.93), "NDSI", "Sentinel-2", "2021-01-01", "2023-12-31",
                      doy = TRUE, other_variable = "NDVI", csv = csv)
  vars <- c("NDSI Sentinel-2", "NDVI Sentinel-2")
  expect_equal(names(p), c("region", "variable", "part", "doy", "label", "value", "n_years"))
  expect_equal(nrow(p), 48)  # 12 months, 2 variables, 2 regions
  expect_equal(unique(p$variable), vars)
  expect_equal(p$part[1:12], as.character(1:12))
  expect_equal(p$label[1:12], month.abb)
  expect_equal(p$value[1], 0.51)  # the median of the January of 2021, 2022 and 2023: 0.50, 0.51 and 0.52
  expect_equal(p$n_years[1:2], c(3, 2))  # February of 2022 without a value
  expect_equal(attr(p, "variables"), vars)
  expect_equal(attr(p, "interannual"), "median")  # by default with other_variable
  expect_null(attr(p, "ylim"))  # none given: each axis from the values of its own variable
  expect_null(attr(p, "other_ylim"))
  expect_equal(attr(p, "units"), c("NDSI Sentinel-2" = "[unitless]", "NDVI Sentinel-2" = "[unitless]"))
  expect_equal(attr(p, "scales"), c("NDSI Sentinel-2" = 10, "NDVI Sentinel-2" = 10))
  expect_match(attr(p, "title"), "^NDSI Sentinel-2 and NDVI Sentinel-2 \\| .*\\| median of the years by day of the year$")
  rows <- attr(p, "rows")
  expect_equal(nrow(rows), 144)  # 36 months, 2 variables, 2 regions
  expect_equal(unique(rows$variable), vars)
  expect_true(all(c("year", "doy") %in% names(rows)))
  expect_s3_class(rows$date, "Date")
  table <- utils::read.csv(csv)  # the profile, what the chart shows
  expect_equal(names(table), c("region", "variable", "part", "doy", "label", "value", "n_years", "sensor", "step",
                               "metric", "stat", "interannual", "unit", "scale_m"))
  expect_equal(nrow(table), 48)
  expect_true(file.exists(attr(p, "readme")))
  refs <- attr(p, "references")
  expect_true(any(grepl("^Hall, D. K., Riggs, G. A., & Salomonson", refs)))  # the NDSI
  expect_true(any(grepl("^Tucker, C. J. \\(1979\\)", refs)))  # and the NDVI, the other variable
  # the errors of Python come before Earth Engine (the region is not even computed), in the words of the call
  reticulate::py_run_string("_mo_services.areas.region = _mo_fail")
  run <- function(...) mo_time_series(mo_bbox(-3.62, 36.86, -3.50, 36.93), "NDSI", "Sentinel-2", "2021-01-01",
                                      "2022-12-31", ...)
  expect_error(run(interannual = "median"), "interannual: only for the chart by day of the year (doy)", fixed = TRUE)
  expect_error(run(ylim = c(-1, 1), other_ylim = c(0, 1)), "ylim, other_ylim: only for the chart by day of the year",
               fixed = TRUE)
  expect_error(run(doy = TRUE, step = "annual", other_variable = "NDVI"), "needs a step shorter than a year")
  expect_error(run(doy = TRUE, interannual = "sum"), "unknown metric between the years (interannual) sum",
               fixed = TRUE)
  expect_error(run(doy = TRUE, other_sensor = "Modis"), "give other_variable")
  expect_error(run(doy = TRUE, metric = "median", other_variable = "SCF", other_sensor = "Landsat",
                   other_metric = "median"),
               "other_variable (the right axis): SCF (Landsat) only takes the metric 'mean'", fixed = TRUE)
  expect_error(run(doy = TRUE, other_variable = "ELEVATION", other_sensor = "Copernicus"),
               "is a fixed layer, without dates")
  expect_error(run(doy = TRUE, other_variable = "NDSI"), "NDSI Sentinel-2 is already the variable of the left axis")
  expect_error(run(doy = TRUE, interannual = "median", ylim = c(1, 0)),
               "ylim: the first number of the y axis (1) must be smaller than the second (0)", fixed = TRUE)
  skip_if_not_installed("ggplot2")
  g <- mo_plot(p)
  # each axis from the minimum to the maximum of its own variable, with a margin of 5 %: the NDSI on the left, the
  # NDVI on the right (the secondary axis: the linear transform from the range of the left axis to its own)
  own <- function(v) {
    r <- range(p$value[p$variable == v], na.rm = TRUE)
    r + c(-1, 1) * 0.05 * diff(r)
  }
  expect_equal(g$coordinates$limits$y, own(vars[1]))
  expect_equal(g$scales$get_scales("y")$secondary.axis$trans(own(vars[1])), own(vars[2]))
  expect_false(isTRUE(all.equal(own(vars[1]), own(vars[2]))))
  expect_false(isTRUE(all.equal(own(vars[1]), c(-1, 1))))
})

test_that("burn severity with the RdNBR: its legend, sensors and errors, without Earth Engine", {
  skip_if_no_python()
  # the classes of Miller & Thode 2007 (Table 4, / 1000) with the colours of their maps in the other tools
  leg <- monitoreo:::burn_legend("RdNBR")
  expect_equal(leg$value, 0:3)
  expect_equal(leg$label, c("Unchanged", "Low severity", "Moderate severity", "High severity"))
  expect_equal(leg$color, c("#0ae042", "#fff70b", "#ff641b", "#a41fd6"))
  expect_equal(leg$rdnbr_min, c(NA, 0.069, 0.316, 0.641))
  expect_equal(leg$rdnbr_max, c(0.069, 0.316, 0.641, NA))
  expect_true("dnbr_min" %in% names(monitoreo:::burn_legend("dNBR")))
  # its variables: Sentinel-2, Landsat and MODIS (Terra and Aqua), only for mo_burn_severity
  v <- mo_variables(text = "RdNBR")
  expect_setequal(unique(v$sensor), c("Sentinel-2", "Landsat", "Modis"))
  expect_setequal(v$collection[v$sensor == "Modis"], c("MODIS/061/MOD09GA", "MODIS/061/MYD09GA"))
  expect_true(all(v$two_periods))
  region <- mo_bbox(-3.0, 36.9, -2.9, 37.0)
  expect_error(mo_time_series(region, "RdNBR", "Modis", "2022-06-01", "2022-08-31"),
               "compute it with burn_severity and index 'RdNBR'", fixed = TRUE)
  # refused before Earth Engine: MODIS and collection only for the RdNBR, and an unknown index
  expect_error(mo_burn_severity(region, "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31", sensor = "Modis"),
               "MODIS only with index RdNBR")
  expect_error(mo_burn_severity(region, "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31", index = "RBR",
                                collection = "MODIS/061/MYD09GA"), "collection is only for the index RdNBR")
  expect_error(mo_burn_severity(region, "2022-06-01", "2022-08-31", "2023-06-01", "2023-08-31", index = "dNDVI"),
               "unknown burn index: use dNBR, RBR or RdNBR")
})

test_that("the dates of the data: the warnings of the period as R warnings, its data under the chart", {
  text <- paste("The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR)) start on",
                "2017-03-28: the period asked for begins on 2016-01-01, so its first 15 months have no data.")
  src <- "COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))"
  rows <- list(list(region = "park", date = "2017-04-01", value = 0.5, n_pixels = 4L, n_images = 1L),
               list(region = "park", date = "2017-05-01", value = 0.6, n_pixels = 4L, n_images = 1L))
  local_mocked_bindings(services = function() list(
    time_series = function(...) list(rows = rows, title = "NDVI Sentinel-2", unit = "[unitless]", scale = 10,
                                     references = list(), credits = list(), data_source = src, warnings = list(text)),
    map_layer = function(...) list(url = "u", data_source = src, warnings = list(text), references = list(),
                                   credits = list())), .package = "monitoreo")
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  expect_warning(ts <- mo_time_series(region, "NDVI", "Sentinel-2", "2016-01-01", "2026-12-31"), "first 15 months")
  expect_equal(attr(ts, "data_source"), src)
  expect_equal(attr(ts, "warnings"), text)
  expect_warning(m <- mo_map_layer(region, "NDVI", "Sentinel-2", "2016-01-01", "2026-12-31"), "start on 2017-03-28")
  expect_equal(m$data_source, src)  # the list of Python as it is
  expect_equal(monitoreo:::source_line(ts), paste("Data:", src))
  expect_null(monitoreo:::source_line(data.frame()))
  # with base graphics (without ggplot2) the line is under the chart too
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_identical(base(ts), ts)
  skip_if_not_installed("ggplot2")
  expect_equal(ggplot2::get_labs(mo_plot(ts))$caption, paste("Data:", src))
})

test_that("the chart of a series fits in 7 x 4 inches, with hollow points in the steps that the warning names", {
  # the summers of the lava of La Palma of 2021: from 2022 the water filter takes a part of it (issue 555)
  long <- paste("LST (Landsat) without snow, clouds and aerosols, season 06-01 to 09-30 | annual mean, spatial mean,",
                "2018-06-01 / 2026-09-30")
  src <- paste0("LANDSAT/LC0", 5:9, "/C02/T1_L2 (USGS Landsat ", 5:9, " Level 2, Collection 2, Tier 1)", collapse = ", ")
  ts <- data.frame(region = "Lava", date = as.Date(paste0(2020:2024, "-06-01")), value = c(43, 44, 47, 49, 48),
                   coverage = c(1, 1, .38, .54, 1), n_images = 6L, low_coverage = c(NA, NA, 1L, 1L, NA),
                   partial = c(NA, NA, NA, NA, 1L))
  attr(ts, "title") <- long
  attr(ts, "ylabel") <- "Land Surface Temperature (LST) [\u00b0C]"
  attr(ts, "data_source") <- src
  expect_equal(monitoreo:::is_low(ts), c(FALSE, FALSE, TRUE, TRUE, FALSE))  # 54 % too: the warning names it
  ts$low_coverage <- NULL  # a table of an older package: only under half of the region
  expect_equal(monitoreo:::is_low(ts), c(FALSE, FALSE, TRUE, FALSE, FALSE))
  ts$low_coverage <- c(NA, NA, 1L, 1L, NA)
  # base graphics
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL, width = 7, height = 4)
  on.exit(grDevices::dev.off(), add = TRUE)
  expect_identical(base(ts), ts)
  skip_if_not_installed("ggplot2")
  p <- mo_plot(ts)
  labels <- ggplot2::get_labs(p)
  for (text in labels[c("title", "caption")]) expect_true(all(nchar(strsplit(text, "\n")[[1]]) <= 105))
  expect_equal(gsub("\n", " ", labels$title), long)  # nothing is left out
  expect_match(gsub("\n", " ", labels$caption), src, fixed = TRUE)
  # each line of both fits in the width of the chart
  grob <- ggplot2::ggplotGrob(p)
  for (part in c("title", "caption")) {
    box <- grob$grobs[[which(grob$layout$name == part)]]
    expect_lt(grid::convertWidth(grid::grobWidth(box$children[[1]]), "inches", valueOnly = TRUE), 7)
  }
  # and the legend has neither: a diamond in the key of a region said that all of it was cut
  shapes <- vapply(p$layers, function(l) isTRUE(l$aes_params$shape %in% c(21, 23)), logical(1))
  expect_equal(sum(shapes), 2)
  expect_true(all(vapply(p$layers[shapes], function(l) identical(l$show.legend, FALSE), logical(1))))
  # the label of the y axis fits beside the panel, which keeps most of the height
  height <- function(g) grid::convertHeight(grid::grobHeight(g), "inches", valueOnly = TRUE)
  axis <- grob$grobs[[which(grob$layout$name == "ylab-l")]]
  around <- sum(grid::convertHeight(grob$heights, "inches", valueOnly = TRUE))  # all but the panel (null units)
  expect_lt(height(axis$children[[1]]), 4 - around)
  # the circles of the low coverage are not the diamonds of the steps cut by the period, and each has its note
  expect_match(gsub("\n", " ", labels$caption), "80 % of its best step", fixed = TRUE)
  expect_match(gsub("\n", " ", labels$caption), "diamond", ignore.case = TRUE)
})

test_that("Earth Engine in restricted mode: a computation that fails says why with its error, without Earth Engine", {
  # the services of Python (monitoreo.services): Earth Engine warns of its restricted mode while it computes (see
  # services.quota_warning), and the computation fails with too many requests
  text <- paste("The shared account of MonitorEO has spent the noncommercial compute quota of its Earth Engine",
                "project for now, and Earth Engine has put it in restricted mode.")
  restricted <- FALSE
  given <- FALSE
  fake <- list(
    shared = function() TRUE,
    quota_warning = function(once = FALSE) {
      if (!restricted || (once && given)) return(NULL)
      given <<- TRUE
      text
    },
    time_series = function(...) {
      restricted <<- TRUE
      stop("ee.ee_exception.EEException: Too many concurrent aggregations.", call. = FALSE)
    })
  mo <- getFromNamespace(".mo", "monitoreo")
  before <- mo$services
  mo$services <- fake
  on.exit(mo$services <- before, add = TRUE)
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  expect_warning(expect_error(mo_time_series(region, "NDVI", "Sentinel-2", "2020-01-01", "2020-12-31"),
                              "Too many concurrent aggregations"),
                 paste(text, "In R: mo_init(\"<your project>\")."), fixed = TRUE)
  # once each time it begins
  expect_no_warning(expect_error(mo_time_series(region, "NDVI", "Sentinel-2", "2020-01-01", "2020-12-31"),
                                 "Too many concurrent aggregations"))
})

test_that("a computation without mo_init() says to run it, and the other errors stay as they are", {
  mo <- getFromNamespace(".mo", "monitoreo")
  before <- mo$services
  on.exit(mo$services <- before, add = TRUE)
  raw <- "ee.ee_exception.EEException: Earth Engine client library not initialized. See http://goo.gle/ee-auth."
  failing <- function(text) list(quota_warning = function(once = FALSE) NULL, shared = function() TRUE,
                                 time_series = function(...) stop(text, call. = FALSE))
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  mo$services <- failing(raw)
  e <- expect_error(mo_time_series(region, "NDVI", "Sentinel-2", "2020-01-01", "2020-12-31"), "run mo_init() first",
                    fixed = TRUE)
  expect_no_match(conditionMessage(e), "client library")
  mo$services <- failing("another error")
  expect_error(mo_time_series(region, "NDVI", "Sentinel-2", "2020-01-01", "2020-12-31"), "^another error$")
})

test_that("a computation without mo_init(), with the services of Python", {
  skip_if_no_python()
  skip_if(reticulate::import("ee")$data$is_initialized(), "Earth Engine is connected")
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  period <- c("2020-01-01", "2020-12-31")
  for (f in list(mo_time_series, mo_region_stats, mo_map_layer, mo_image)) {
    expect_error(f(region, "NDVI", "Sentinel-2", period[1], period[2]), "run mo_init() first", fixed = TRUE)
  }
  p <- list(analysis = "region_stats", parameters = list(region = region, variable = "NDVI", sensor = "Sentinel-2",
                                                         start = period[1], end = period[2]))
  expect_error(mo_run_parameters(p), "run mo_init() first", fixed = TRUE)
})

test_that("a Python of micromamba that reticulate cannot start: the message says to set RETICULATE_CONDA", {
  hint <- getFromNamespace("other_python", "monitoreo")
  text <- hint("/envs/mo/bin/python", "/usr/bin/python3", "")
  expect_match(text, "RETICULATE_PYTHON is /envs/mo/bin/python, but reticulate did not start it", fixed = TRUE)
  expect_match(text, 'RETICULATE_CONDA = "/path/to/micromamba"', fixed = TRUE)
  expect_match(hint("/envs/mo/bin/python", "/usr/bin/python3", "/opt/micromamba"), 'RETICULATE_CONDA = "/opt/micromamba"',
               fixed = TRUE)
  expect_null(hint("/usr/bin/python3", "/usr/bin/python3", ""))
  expect_null(hint("", "/usr/bin/python3", ""))
  expect_null(hint("managed", "/usr/bin/python3", ""))
})

test_that("two virtual environments of the same Python are two Pythons, and a folder is that of its Python", {
  hint <- getFromNamespace("other_python", "monitoreo")
  skip_on_os("windows")  # links
  dir <- tempfile()
  python <- vapply(c("base", "a", "b"), function(e) {
    dir.create(file.path(dir, e, "bin"), recursive = TRUE)
    file.path(dir, e, "bin", "python")
  }, "")
  file.create(python[["base"]], file.path(dir, c("a", "b"), "pyvenv.cfg"))
  file.symlink(python[["base"]], python[c("a", "b")])
  expect_match(hint(python[["a"]], python[["b"]], ""), "did not start it", fixed = TRUE)
  expect_match(hint(python[["a"]], python[["base"]], ""), "did not start it", fixed = TRUE)
  expect_null(hint(python[["a"]], python[["a"]], ""))
  expect_null(hint(dirname(python[["a"]]), python[["a"]], ""))
})

test_that("another Python that also has monitoreo: a warning, once, with its version", {
  skip_if_no_python()
  mo <- getFromNamespace(".mo", "monitoreo")
  before <- mo$services
  on.exit(mo$services <- before)
  services <- getFromNamespace("services", "monitoreo")
  mo$services <- NULL
  local_mocked_bindings(other_python = function(...) "RETICULATE_PYTHON is A, but reticulate did not start it and uses B",
                        version_check = function(py) NULL, quota_check = function(...) NULL, .package = "monitoreo")
  expect_warning(services(), "uses B. Meanwhile, MonitorEO computes with the package monitoreo [0-9.]+ of that other Python")
  expect_silent(services())
  mo$services <- NULL
  local_mocked_bindings(other_python = function(...) NULL, .package = "monitoreo")
  expect_silent(services())
})

test_that("a variable with a single sensor does not ask for it", {
  skip_if_no_python()
  check <- getFromNamespace("check_data", "monitoreo")
  expect_silent(check("CF", NULL, "MODIS/061/MYD09GA"))  # the sensor of its collection
  expect_error(check("CF", NULL, "MODIS/061/MOD13Q1"), "the catalog has no CF of the collection", fixed = TRUE)
  expect_silent(check("SPEI12", NULL))
  expect_error(check("NDVI", NULL), "give the sensor of NDVI")
  expect_error(check("xqzzt", NULL), "it is not in the catalog")
})

test_that("a unit not found at level 1: the message says that a municipality of Spain has the name", {
  skip_if_no_python()
  real <- reticulate::import("monitoreo.services", convert = TRUE)
  near <- list(list(GAUL1_CODE = 1L, GAUL1_NAME = "Isla", closest = TRUE))
  for (rows in list(list(), near)) {
    local_mocked_bindings(services = function() list(find_admin_units = function(...) rows,
                                                     level_hint = real$level_hint), .package = "monitoreo")
    expect_message(mo_admin_units("Isla Mayor"),
                   "There is a municipality of Spain with that name: use level 3 (Isla Mayor, 41902)", fixed = TRUE)
  }
  expect_message(mo_admin_units("zzzz", country = "PRT"), "the closest names. For a whole island", fixed = TRUE)
  local_mocked_bindings(services = function() list(find_admin_units = function(...) list(), level_hint = real$level_hint),
                        .package = "monitoreo")
  expect_message(mo_admin_units("La Gomera"), "38036). For a whole island, use the region mo_island(lon, lat)", fixed = TRUE)
  expect_message(mo_admin_units("Lanzarote"), "spelling. For a whole island, use the region mo_island(lon, lat)", fixed = TRUE)
})

test_that("the dates of the data from Python, without Earth Engine: a period without images is an error", {
  skip_if_no_python()
  d <- mo_describe("NDVI", "Sentinel-2")
  expect_equal(d$data_dates$start, "2017-03-28")
  expect_null(d$data_dates$end)  # it goes on
  expect_match(d$data_source, "Level-2A (SR)", fixed = TRUE)
  expect_null(mo_describe("ELEVATION", "Copernicus")$data_dates)  # a fixed layer, without dates
  region <- mo_bbox(-3.45, 37.02, -3.30, 37.12)
  expect_error(mo_time_series(region, "NDVI", "Sentinel-2", "2015-01-01", "2016-12-31"),
               "start on 2017-03-28: the period asked for, 2015-01-01 to 2016-12-31, ends before them", fixed = TRUE)
})

test_that("time series, statistics and map with Earth Engine", {
  skip_if_no_python()
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  region <- mo_bbox(-3.62, 36.86, -3.50, 36.93)
  ts <- mo_time_series(region, "NDVI", "Sentinel-2", "2021-05-01", "2021-07-31")
  expect_equal(nrow(ts), 3)
  expect_s3_class(ts$date, "Date")
  expect_true(all(ts$value > 0 & ts$value < 1))
  expect_match(attr(ts, "title"), "NDVI Sentinel-2")
  expect_true(any(grepl("^Gorelick", attr(ts, "references"))) && any(grepl("Copernicus", attr(ts, "credits"))))
  expect_s3_class(mo_plot(ts), "ggplot")
  st <- mo_region_stats(region, "LST", "Modis", "2021-06-01", "2021-08-31", metric = "mean")
  expect_true(st$min <= st$max)
  m <- mo_map_layer(region, "NDVI", "Modis", "2021-01-01", "2021-12-31")
  expect_match(m$url, "^https://.*\\{z\\}")
  img <- mo_image(region, "NDVI", "Modis", "2021-01-01", "2021-12-31")
  expect_true(inherits(img$image, "ee.image.Image"))
})

test_that("regions from sf", {
  skip_if_no_python()
  skip_if_not_installed("sf")
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  p <- sf::st_sfc(sf::st_polygon(list(rbind(c(445000, 4079000), c(449000, 4079000), c(449000, 4084000),
                                            c(445000, 4084000), c(445000, 4079000)))), crs = 25830)
  x <- sf::st_sf(zona = "oeste", geometry = p)
  ts <- mo_time_series(mo_sf(x, "zona"), "NDVI", "Sentinel-2", "2021-01-01", "2021-12-31", step = "annual")
  expect_equal(ts$region, "oeste")
})

test_that("download of a recipe and of a map", {
  skip_if_no_python()
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  out <- tempfile()
  region <- mo_bbox(-3.62, 36.86, -3.50, 36.93)
  recipe <- list(study = list(resolution = 250), period = c("2021-01-01", "2021-12-31"),
                 variables = list(list(index = "NDVI", sensor = "Modis", metric = c("p5", "p95"))))
  plan <- mo_download_variables(recipe, region, out, dry_run = TRUE)
  expect_equal(plan$files[[2]]$file, "2_NDVI_MODIS_p95.tif")
  res <- mo_download_variables(recipe, region, out)
  expect_true(res$done)
  expect_true(all(file.exists(file.path(out, c("1_NDVI_MODIS_p5.tif", "2_NDVI_MODIS_p95.tif")))))
  img <- mo_download_image(region, "NDVI", "Modis", "2021-01-01", "2021-12-31", file.path(out, "ndvi.tif"),
                           resolution = 250)
  expect_equal(img$grid$crs, "EPSG:32630")
  expect_true(file.exists(img$file))
})

test_that("true colour with Earth Engine", {
  skip_if_no_python()
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  region <- mo_bbox(-3.62, 36.86, -3.50, 36.93)
  x <- mo_download_rgb(region, "NDVI", "Sentinel-2", "2021-06-01", "2021-06-30", tempfile(fileext = ".tif"),
                       resolution = 60)
  expect_true(file.exists(x$file))
  expect_equal(unlist(x$bands), c("red", "green", "blue"))
  expect_equal(reticulate::import("osgeo.gdal")$Open(x$file)$RasterCount, 3)  # a GeoTIFF of three bands
  expect_equal(x$grid$crs, "EPSG:32630")
  expect_true(x$min < x$max)
  expect_null(x$palette)
  m <- mo_rgb_map(region, "NDVI", "Sentinel-2", "2021-06-01", "2021-06-30")
  expect_match(m$url, "^https://.*\\{z\\}")
  expect_match(m$name, "true colour$")
  expect_true(m$min < m$max)
  img <- mo_image(region, "NDVI", "Sentinel-2", "2021-06-01", "2021-06-30", rgb = TRUE)
  expect_equal(unlist(img$image$bandNames()$getInfo()), c("red", "green", "blue"))
  expect_equal(unlist(img$vis$bands), c("red", "green", "blue"))
})

test_that("seasonal trends and comparison of periods", {
  skip_if_no_python()
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  region <- mo_bbox(-3.62, 36.86, -3.50, 36.93)
  tr <- mo_trend_table(region, "NDVI", "Modis", "2014-01-01", "2021-12-31", step = "annual")
  expect_equal(tr$key, "all")
  expect_equal(tr$n, 8)
  expect_equal(nrow(attr(tr, "yearly")), 8)
  cmp <- mo_compare_series(region, "NDVI", "Modis", "2016-01-01", "2018-12-31", "2021-01-01", "2021-12-31")
  expect_equal(nrow(cmp), 12)
  expect_equal(cmp$difference, cmp$other - cmp$reference)
  f <- tempfile(fileext = ".tif")
  d <- mo_download_trend(region, "NDVI", "Modis", "2014-01-01", "2021-12-31", f)
  expect_equal(unlist(d$bands), c("slope", "tau", "z", "p_value", "intercept", "n"))
})

test_that("data of Earth Engine by its ID with Earth Engine", {
  skip_if_no_python()
  skip_if(Sys.getenv("EE_PROJECT") == "", "EE_PROJECT not set")
  mo_init()
  region <- mo_bbox(-3.62, 36.86, -3.50, 36.93)
  # a collection of images with dates, of the Earth Engine data catalog
  a <- mo_asset("IDAHO_EPSCOR/TERRACLIMATE")
  expect_equal(a$type, "image_collection")
  expect_equal(a$use, "collection")
  expect_equal(a$source, "Earth Engine data catalog")
  expect_true("pr" %in% vapply(a$bands, function(b) b$band, ""))
  expect_equal(a$arguments$collection, "IDAHO_EPSCOR/TERRACLIMATE")
  expect_true(any(grepl("10.1038/sdata.2017.191", capture.output(mo_references(a)), fixed = TRUE)))
  ts <- mo_time_series(region, collection = "IDAHO_EPSCOR/TERRACLIMATE", band = "pr", unit = "mm",
                       start = "2021-01-01", end = "2021-06-30")
  expect_equal(nrow(ts), 6)
  expect_true(all(ts$value >= 0))
  expect_equal(attr(ts, "unit"), "mm")
  expect_match(attr(ts, "title"), "IDAHO_EPSCOR/TERRACLIMATE pr", fixed = TRUE)
  expect_true(any(grepl("^Abatzoglou", attr(ts, "references"))))
  # a fixed image: maps and their statistics
  expect_equal(mo_asset("WORLDCLIM/V1/BIO")$use, "image")
  st <- mo_region_stats(region, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
  expect_true(st$mean > 5 && st$mean < 25)  # the annual mean temperature, in degrees Celsius
  expect_equal(attr(st, "unit"), "degC")
  expect_equal(attr(st, "title"), "WORLDCLIM/V1/BIO bio01")
  img <- mo_image(region, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
  expect_true(inherits(img$image, "ee.image.Image"))
  expect_equal(img$name, "WORLDCLIM/V1/BIO bio01")
  expect_true(img$vis$min < img$vis$max)
  expect_true(length(img$references) > 0)
  m <- mo_map_layer(region, image = "WORLDCLIM/V1/BIO", band = "bio01", band_scale = 0.1, unit = "degC")
  expect_match(m$url, "^https://.*\\{z\\}")
  expect_equal(m$unit, "degC")
  # an image given as a collection
  expect_error(mo_time_series(region, collection = "WORLDCLIM/V1/BIO", band = "bio01", start = "2021-01-01",
                              end = "2021-06-30"), "give it as image=")
})

test_that("the sections of the manual of the variables of a result", {
  wiki <- reticulate::import("monitoreo.wiki", convert = TRUE)
  res <- list(manual = wiki$variable_links(list(variable = "NDVI", other_variable = "NDSI")))
  out <- capture.output(urls <- mo_manual(res))
  expect_equal(names(urls), c("NDVI", "NDSI"))
  expect_match(urls[["NDVI"]], "wiki/Concepts#ndvi-normalized-difference-vegetation-index$")
  expect_match(out[1], "^NDVI: Normalized Difference Vegetation Index: https://")
  capture.output(es <- mo_manual(res, "es"))
  expect_match(es[["NDVI"]], "wiki/Conceptos#ndvi-")
  df <- structure(data.frame(x = 1), manual = res$manual)  # a data.frame with its attribute (cited)
  capture.output(expect_equal(mo_manual(df), urls))
})

test_that("the municipalities of Spain by their names, without Earth Engine", {
  skip_if_no_python()
  expect_equal(mo_admin("Monachil", level = 3), list(admin3 = list("18134")))
  expect_equal(mo_admin("monachil", level = 3), mo_admin(18134, level = 3))  # any case
  expect_equal(mo_admin("Granada", level = 3), list(admin3 = list("18087")))  # that very name, not Alhama de Granada
  expect_error(mo_admin("Nowhere at all", level = 3), "no municipality of Spain")
  expect_equal(mo_admin("Malaga", level = 3), list(admin3 = list("29067")))  # without its accent, not Velez-Malaga
  expect_equal(mo_admin("leon", level = 3), mo_admin("Le\u00f3n", level = 3))
  expect_error(mo_admin(NA, level = 3), "not NA")
  expect_error(mo_admin("Monachill", level = 3), "the closest names: Monachil (Granada) 18134", fixed = TRUE)  # a typo
  expect_equal(mo_admin(100000, level = 2), list(admin2 = list(100000L)))  # not "1e+05"
  expect_false(any(grepl("NA", unlist(mo_admin(c("18134", "Monachil"), level = 3)))))
})

test_that("a part of a result keeps its attributes, and the bars of mo_plot", {
  x <- structure(data.frame(date = as.Date("2020-01-01") + 0:3, value = c(10, 20, 30, 40)), title = "SCD",
                 unit = "d", bars = TRUE, references = "A (2020).", class = c("mo_result", "data.frame"))
  part <- x[x$date >= as.Date("2020-01-03"), ]
  expect_equal(nrow(part), 2)
  expect_identical(attr(part, "bars"), TRUE)
  expect_equal(attr(part, "title"), "SCD")
  expect_equal(attr(head(x, 2), "references"), "A (2020).")
  expect_s3_class(part, "mo_result")
  expect_equal(x$value[2], 20)
  expect_equal(x[, "value"], c(10, 20, 30, 40))  # one column: a vector, as for a data.frame
  expect_equal(attr(x[, c("date", "value")], "unit"), "d")
  skip_if_not_installed("ggplot2")
  expect_true(any(vapply(mo_plot(part)$layers, function(l) inherits(l$geom, "GeomCol"), TRUE)))  # its bars too
})

test_that("a warning when the versions of the R and Python packages differ", {
  r <- as.character(utils::packageVersion("monitoreo"))
  expect_silent(version_check(r))
  expect_warning(version_check("0.0.1"), "mo_install()", fixed = TRUE)
})

test_that("the message when attached is short and names the projects", {
  msg <- paste(.about$short[["en"]], .about$citation)
  for (code in c("PID2023-151939OB-I00", "C-EXP-074-UGR23", "PCI 2025-163175", "mo_about()")) {
    expect_true(grepl(code, msg, fixed = TRUE), info = code)
  }
})

# The chart of a result R with base graphics (without ggplot2), to a null device: what mo_plot returns.
base_plot <- function(r) {
  base <- mo_plot
  environment(base) <- list2env(list(requireNamespace = function(...) FALSE), parent = environment(mo_plot))
  grDevices::pdf(NULL)
  on.exit(grDevices::dev.off(), add = TRUE)
  base(r)
}

# The classes of the geoms of the layers of the ggplot P.
geoms <- function(p) vapply(p$layers, function(l) class(l$geom)[1], "")

test_that("mo_plot of the recovery metrics: the series, the event, the reference and its times", {
  dates <- format(seq(as.Date("2000-01-01"), by = "month", length.out = 48))
  series <- c(lapply(seq_along(dates), function(i) list(region = "burned", date = dates[i], value = 0.6 - 0.3 * (i > 24))),
              lapply(seq_along(dates), function(i) list(region = "control", date = dates[i], value = 0.6)))
  sent <- NULL
  local_mocked_bindings(services = function() list(recovery_metrics = function(...) {
    sent <<- list(...)
    list(rows = list(list(series = "affected", region = "burned", reference_median = 0.6, reference_mad = 0.02,
                          S95 = -0.3, RRT_years = NULL, tINF = "2002-06-01", tREF = NULL, tEQ = "2003-01-01"),
                     list(series = "control", region = "control", reference_median = 0.6, reference_mad = 0.01,
                          S95 = 0, RRT_years = NULL, tINF = NULL, tREF = NULL, tEQ = NULL)),
         series = series, event = "2002-01-01", unit = "1", title = "Recovery of NDVI after 2002-01-01",
         metrics = list(), references = list(), credits = list())
  }), .package = "monitoreo")
  x <- mo_recovery_metrics(mo_bbox(-3.0, 36.9, -2.9, 37.0), "NDVI", "Landsat", "2000-01-01", "2003-12-31",
                           event = "2002-01-01", affected = "burned", control = "control", csv = "~/rec.csv")
  expect_equal(sent$csv, path.expand("~/rec.csv"))
  expect_equal(attr(x, "analysis"), "recovery_metrics")
  expect_equal(attr(x, "event"), "2002-01-01")
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_s3_class(p, "ggplot")
  expect_equal(nrow(p$data), 96)  # the series of both features
  expect_equal(rlang::as_label(p$mapping$colour), "region")
  vlines <- p$layers[geoms(p) == "GeomVline"]
  expect_equal(vlines[[1]]$data$xintercept, as.Date("2002-01-01"))  # the event
  expect_equal(vlines[[2]]$data$xintercept, as.Date(c("2002-06-01", "2003-01-01")))  # tINF and tEQ, not tREF
  rect <- p$layers[[which(geoms(p) == "GeomRect")]]
  expect_equal(unlist(rect$data[c("ymin", "ymax")], use.names = FALSE), c(0.58, 0.62))  # median ± MAD of the affected area
  expect_s3_class(base_plot(x), "mo_result")
  # without the columns of the reference: the chart without its interval
  expect_false("GeomRect" %in% geoms(mo_plot(x[, c("series", "S95")])))
  # the steps without data: a dashed line between those measured, none across the event, and the line that says it
  expect_false(any(grepl("dashed", p$labels$caption)))
  gaps <- x
  s <- attr(gaps, "series")
  s$value[s$region == "burned" & s$date %in% as.Date(c("2000-05-01", "2000-06-01", "2001-12-01", "2002-01-01"))] <- NA
  attr(gaps, "series") <- s
  parts <- measured_segments(s, as.Date("2002-01-01"), "monthly")
  burned <- parts[parts$region == "burned", ]
  expect_equal(burned$x[burned$gap], as.Date("2000-04-01"))
  expect_equal(burned$xend[burned$gap], as.Date("2000-07-01"))
  expect_false(any(burned$x < as.Date("2002-01-01") & burned$xend > as.Date("2002-01-01")))
  expect_equal(sum(!burned$gap), 41)
  expect_equal(measured_segments(s, as.Date("2002-01-01")), parts)  # without the step, that of the dates
  # the summer of the fire has its effect already and is dated before it: no line to it from the years before
  summers <- data.frame(region = "burned", date = as.Date(sprintf("%d-05-01", 2006:2015)),
                        value = c(0.33, 0.30, NA, NA, NA, NA, 0.01, 0.04, NA, 0.10))
  ends <- function(event, years = c("05-01", "09-30"), s = summers) {
    p <- measured_segments(s, as.Date(event), "annual", years)
    paste0(format(p$x, "%Y"), ifelse(p$gap, "..", "-"), format(p$xend, "%Y"))
  }
  expect_equal(ends("2012-08-04"), c("2006-2007", "2012-2013", "2013..2015"))
  expect_equal(ends("2012-11-04"), c("2006-2007", "2007..2012", "2013..2015", "2012-2013")[c(1, 2, 4, 3)])  # after that summer
  whole <- transform(summers, value = ifelse(is.na(value), 0.3, value))
  expect_false("2011-2012" %in% ends("2012-08-04", s = whole))
  expect_true("2012-2013" %in% ends("2012-08-04", s = whole))
  expect_true("2011-2012" %in% ends("2012-11-04", s = whole))
  q <- mo_plot(gaps)
  dashed <- q$layers[geoms(q) == "GeomSegment"]
  expect_equal(length(dashed), 2)
  expect_equal(nrow(dashed[[2]]$data), 1)
  expect_match(gsub("\n", " ", q$labels$caption), "Thin dashed line: no data, filled by interpolation")
  expect_s3_class(base_plot(gaps), "mo_result")
  # a value with no line to another one is a point
  s$value[s$region == "burned"] <- NA
  s$value[s$region == "burned" & s$date == as.Date("2001-03-01")] <- 0.5
  attr(gaps, "series") <- s
  q <- mo_plot(gaps)
  expect_equal(nrow(q$layers[[which(geoms(q) == "GeomPoint")]]$data), 1)
  # a result without its series: a clear error
  expect_error(mo_plot(structure(data.frame(series = "affected", S95 = 1, RRT_years = 1),
                                 analysis = "recovery_metrics")), "no time series")
})

test_that("mo_plot of the anomalies: the z of each step, not the value, with the lines of the threshold", {
  rows <- lapply(1:6, function(i) list(region = if (i <= 3) "a" else "b", date = sprintf("200%d-01-01", (i - 1) %% 3),
                                       value = 100 + i, reference_mean = 100, reference_std = 2,
                                       reference_n = 3L, z = c(-2, 0.5, 1.8, NA, -0.3, 2.5)[i]))
  sent <- NULL
  local_mocked_bindings(services = function() list(anomalies = function(...) {
    sent <<- list(...)
    list(rows = rows, episodes = list(), threshold = 1.5, title = "Anomalies of NDVI", references = list(),
         credits = list())
  }), .package = "monitoreo")
  x <- mo_anomalies(mo_bbox(-3.0, 36.9, -2.9, 37.0), "NDVI", "Modis", "2000-01-01", "2002-12-31", step = "annual",
                    csv = "~/anomalies.csv")
  expect_equal(sent$csv, path.expand("~/anomalies.csv"))
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_equal(rlang::as_label(p$mapping$y), "z")
  expect_false("value" %in% names(p$data))
  expect_equal(p$data$z, c(-2, 0.5, 1.8, -0.3, 2.5))  # without the step without z
  expect_equal(p$data$ink, c("#8c510a", "#01665e", "#01665e", "#8c510a", "#01665e"))  # brown below 0, green above
  h <- p$layers[geoms(p) == "GeomHline"]
  expect_equal(sort(h[[1]]$data$yintercept), c(-1.5, 1.5))
  expect_s3_class(p$facet, "FacetWrap")  # a panel per region
  expect_s3_class(base_plot(x), "mo_result")
  # the threshold of the result
  attr(x, "threshold") <- 2
  expect_equal(sort(mo_plot(x)$layers[geoms(p) == "GeomHline"][[1]]$data$yintercept), c(-2, 2))
})

test_that("mo_plot of the image count: the observations as bars, the coverage on a right axis; csv expanded", {
  rows <- lapply(1:4, function(i) list(region = "valley", date = sprintf("199%d-01-01", i), n_images = 10L * i,
                                       observations = c(4, 0, 8, 6)[i], coverage = c(1, 0, 0.5, 0.75)[i],
                                       n_pixels = 100L))
  sent <- NULL
  local_mocked_bindings(services = function() list(image_count = function(...) {
    sent <<- list(...)
    list(rows = rows, summary = list(list(region = "valley", n_steps = 4L)), title = "Images of NDVI",
         scale = 30, references = list(), credits = list())
  }), .package = "monitoreo")
  x <- mo_image_count(mo_bbox(-0.10, 42.64, -0.03, 42.68), "NDVI", "Landsat", "1991-01-01", "1994-12-31",
                      csv = "~/images.csv", chart = "~/images.png")
  expect_equal(sent$csv, path.expand("~/images.csv"))
  expect_equal(sent$chart, path.expand("~/images.png"))
  expect_false(startsWith(sent$csv, "~"))
  mo_image_count(mo_bbox(-0.10, 42.64, -0.03, 42.68), "NDVI", "Landsat", "1991-01-01", "1994-12-31")
  expect_null(sent$csv)
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_true(all(c("GeomCol", "GeomLine") %in% geoms(p)))
  expect_equal(rlang::as_label(p$layers[[1]]$mapping$y), "observations")
  b <- ggplot2::ggplot_build(p)
  expect_equal(max(b$data[[2]]$y), 8)  # the coverage 1 at the top of the bars (8 observations)
  expect_equal(p$scales$get_scales("y")$secondary.axis$name, "coverage (0 to 1)")
  expect_s3_class(base_plot(x), "mo_result")
  # a period without any valid observation: an empty chart, not an error
  empty <- x
  empty$observations <- NA_real_
  empty$coverage <- NA_real_
  expect_s3_class(mo_plot(empty), "ggplot")
  expect_s3_class(base_plot(empty), "mo_result")
})

test_that("mo_plot of the area of each class: its classes keep their colours; the changes of a land cover map", {
  answer <- list(mode = "landcover", title = "Area of each class of CORINE Land Cover 2018", unit = "", scale = 100,
                 rows = list(list(region = "park", class = 311L, label = "311 Broad-leaved forest", landcover = "trees",
                                  ha = 120.5, percent = 60),
                             list(region = "park", class = 321L, label = "321 Natural grasslands",
                                  landcover = "grassland", ha = 80.3, percent = 40),
                             list(region = "park", class = 512L, label = "512 Water bodies", landcover = "water",
                                  ha = 0, percent = 0)),
                 # as Python: each class of the map with the colour of its broad land cover
                 classes = list(list(class = 311L, label = "311 Broad-leaved forest", colour = "397d49"),
                                list(class = 321L, label = "321 Natural grasslands", colour = "88b053"),
                                list(class = 512L, label = "512 Water bodies", colour = "419bdf")),
                 references = list(), credits = list())
  sent <- NULL
  local_mocked_bindings(services = function() list(area_by_class = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  x <- mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), landcover = "CORINE", year = 2018)
  expect_equal(attr(x, "classes")$colour, c("397d49", "88b053", "419bdf"))  # the palette
  expect_equal(attr(x[1:2, ], "classes")$class, c(311L, 321L, 512L))  # also of a part
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_equal(nrow(p$data), 2)  # the classes with area
  fill <- p$scales$get_scales("fill")$palette(2)
  expect_equal(unname(fill[c("311 Broad-leaved forest", "321 Natural grasslands")]), c("#397d49", "#88b053"))
  expect_true("GeomText" %in% geoms(p))  # its percent
  # two features with the same name: apart, as in the chart of Python, not stacked
  same <- answer
  same$rows <- c(answer$rows[1:2], answer$rows[1:2])
  same$rows[[3]]$ha <- 2
  answer <- same
  p <- mo_plot(mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), landcover = "CORINE", year = 2018))
  expect_equal(unique(p$data$region), c("park", "park (2)"))
  expect_equal(p$data$ha, c(120.5, 80.3, 2, 80.3))
  # the classes of a categorical layer, by their codes; of the breaks, by their labels
  answer$mode <- "classes"
  answer$rows <- list(list(region = "park", class = 805L, label = "805 Southwest Iberian", ha = 100, percent = 100))
  answer$classes <- list(list(class = 805L, label = "805 Southwest Iberian", colour = "#a87000"))
  p <- mo_plot(mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), "ECOREGION", "RESOLVE"))
  expect_equal(unname(p$scales$get_scales("fill")$palette(1)), "#a87000")
  # the changes from one year to another: the largest ones, without the classes that stay, by the class they go to
  answer <- list(mode = "transitions", title = "Changes of the classes of CORINE from 2006 to 2018",
                 rows = list(list(region = "park", from_class = 311L, from_label = "311 Broad-leaved forest",
                                  from_landcover = "trees", to_class = 311L, to_label = "311 Broad-leaved forest",
                                  to_landcover = "trees", ha = 100, percent = 80),
                             list(region = "park", from_class = 311L, from_label = "311 Broad-leaved forest",
                                  from_landcover = "trees", to_class = 321L, to_label = "321 Natural grasslands",
                                  to_landcover = "grassland", ha = 20, percent = 16),
                             list(region = "park", from_class = 321L, from_label = "321 Natural grasslands",
                                  from_landcover = "grassland", to_class = 311L, to_label = "311 Broad-leaved forest",
                                  to_landcover = "trees", ha = 5, percent = 4)),
                 by_pair = list(list(region = "park", year = 2006L, other_year = 2012L, ha = 20, percent = 16),
                                list(region = "park", year = 2012L, other_year = 2018L, ha = 5, percent = 4)),
                 classes = answer$classes, references = list(), credits = list())
  answer$classes <- list(list(class = "trees", label = "Trees", colour = "397d49"),
                         list(class = "grassland", label = "Grassland", colour = "88b053"))
  x <- mo_area_by_class(mo_bbox(-3.45, 37.02, -3.30, 37.12), landcover = "CORINE", year = 2006, other_year = 2018)
  expect_equal(sent$other_year, 2018L)
  expect_equal(attr(x, "by_pair")$ha, c(20, 5))
  expect_equal(attr(x, "by_pair")$other_year, c(2012L, 2018L))
  p <- mo_plot(x)
  expect_equal(as.character(p$data$what), c("311 Broad-leaved forest -> 321 Natural grasslands",
                                            "321 Natural grasslands -> 311 Broad-leaved forest"))
  expect_equal(p$data$colour, c("#88b053", "#397d49"))  # the colour of the class it goes to
  expect_s3_class(base_plot(x), "mo_result")
})

test_that("the areas of a trend: the false discovery rate reaches the services, and what chance alone would give", {
  sent <- NULL
  row <- function(class, label, ha, chance) list(region = "park", class = class, label = label, ha = ha, percent = 10,
                                                 coverage = 1, by_chance_ha = chance)
  answer <- list(mode = "trend", title = "Area of each class of the trend of LSWI (p < 0.05)", unit = "", scale = 30,
                 rows = list(row(-1L, "significant decrease", 300, 25), row(0L, "no significant trend", 690, NULL),
                             row(1L, "significant increase", 10, 25)),
                 by_chance = list(expected_ha = 50, alpha = 0.05, text = "Expected by chance: about 50 ha"),
                 classes = list(list(class = -1L, label = "significant decrease", colour = "8c510a")),
                 references = list(), credits = list())
  local_mocked_bindings(services = function() list(area_by_class = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  box <- mo_bbox(-4.21, 36.845, -4.13, 36.915)
  expect_message(x <- mo_area_by_class(box, "LSWI", "Landsat", "1985-01-01", "2026-12-31", trend = TRUE), "about 50 ha")
  expect_null(sent$fdr)
  expect_equal(x$by_chance_ha, c(25, NA, 25))
  expect_equal(attr(x, "by_chance")$expected_ha, 50)
  answer$fdr <- list(q = 0.1, p_star = 0.01, m = 1000)
  x <- suppressMessages(mo_area_by_class(box, "LSWI", "Landsat", "1985-01-01", "2026-12-31", trend = TRUE, fdr = 0.1))
  expect_equal(sent$fdr, 0.1)
  expect_equal(attr(x, "fdr")$p_star, 0.01)
})

test_that("the area of each class through time: the step reaches the services, key figures and chart", {
  sent <- NULL
  row <- function(date, class, label, ha, ...) list(region = "lake", date = date, class = class, label = label, ha = ha,
                                                    percent = 50, coverage = 1, no_data_ha = 0, n_images = 5L, ...)
  key <- function(name, ha) list(date = paste0(name, "-09-01"), name = name, ha = ha, coverage = 1, no_data_ha = 0)
  answer <- list(mode = "breaks", title = "Area of each class of NDWI", unit = "", scale = 10, step = "annual",
                 season = list("09-01", "09-30"),
                 rows = list(row("2018-09-01", 0L, "below 0", 100), row("2018-09-01", 1L, "0 or more", 300),
                             row("2019-09-01", 0L, "below 0", NULL), row("2019-09-01", 1L, "0 or more", NULL),
                             row("2020-09-01", 0L, "below 0", 250, low_coverage = 1L),
                             row("2020-09-01", 1L, "0 or more", 90, low_coverage = 1L),
                             row("2021-09-01", 0L, "below 0", 280, partial = 1L),
                             row("2021-09-01", 1L, "0 or more", 120, partial = 1L)),
                 summary = list(list(region = "lake", class = 0L, label = "below 0", first = NULL, lowest = NULL,
                                     highest = NULL, last = NULL, changes = NULL, n_steps = 0L, left_out = list()),
                                list(region = "lake", class = 1L, label = "0 or more", first = key("2018", 300),
                                     lowest = key("2018", 300), highest = key("2018", 300), last = key("2022", 150),
                                     changes = list(first_last = list(ha = -150, percent = -50, unsure = FALSE),
                                                    first_lowest = NULL, lowest_last = NULL),
                                     trend = list(slope = -12.5, p_value = 0.01, p_ar1 = 0.07, significant = TRUE,
                                                  unsure = FALSE, n = 12L),
                                     n_steps = 2L, left_out = list())),
                 classes = list(list(class = 0L, label = "below 0", colour = "d9d9d9"),
                                list(class = 1L, label = "0 or more", colour = "2171b5")),
                 references = list(), credits = list())
  local_mocked_bindings(services = function() list(area_by_class = function(...) {
    sent <<- list(...)
    answer
  }), .package = "monitoreo")
  box <- mo_bbox(-4.21, 36.845, -4.13, 36.915)
  x <- mo_area_by_class(box, "NDWI", "Sentinel-2", "2018-01-01", "2022-12-31", breaks = 0, step = "annual",
                        season = c("09-01", "09-30"))
  expect_identical(sent[[15]], "annual")  # step
  expect_equal(attr(x, "step"), "annual")
  key <- attr(x, "summary")
  expect_equal(nrow(key), 2)
  expect_equal(key$first_last_percent, c(NA, -50))
  expect_equal(key$last_step, c(NA, "2022"))
  expect_equal(key$first_date, as.Date(c(NA, "2018-09-01")))
  expect_equal(key$trend_slope, c(NA, -12.5))  # NA without a trend: few years, or another step
  expect_equal(key$trend_p_ar1, c(NA, 0.07))
  expect_equal(key$trend_significant, c(NA, TRUE))
  expect_equal(key$trend_n, c(NA, 12L))
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_equal(nrow(p$data), 6)  # no row for the year without data
  expect_equal(length(unique(p$data$run)), 4)  # and no line across it
  expect_match(p$labels$caption, "part of the region or of the days seen")
  expect_match(gsub("\n", " ", p$labels$caption), "only a part of the days")
  expect_silent(ggplot2::ggplot_build(p))
  expect_s3_class(base_plot(x), "mo_result")
  # without a step nothing is sent: Python takes the whole period, or a year for the trend
  answer$rows <- answer$rows[1:2]
  mo_area_by_class(box, "ELEVATION", "Copernicus", breaks = c(1500, 2000))
  expect_null(sent[[15]])
})

test_that("mo_plot of the burn severity: the hectares of each class in its colour; the range of the RBR", {
  cls <- function(c, label, ha) list(region = "fire", class = c, label = label, dnbr_min = NULL, dnbr_max = NULL,
                                     ha = ha)
  answer <- list(index = "dNBR", classes = list(cls(0L, "Unburned", 50), cls(1L, "Low severity", 10),
                                                cls(4L, "High severity", 3)),
                 burned_ha = list(fire = 13), title = "Burn severity (dNBR)", references = list(), credits = list())
  local_mocked_bindings(services = function() list(burn_severity = function(...) answer),
                        burn_legend = function(index) data.frame(value = c(0L, 1L, 4L),
                                                                 label = c("Unburned", "Low severity", "High severity"),
                                                                 color = c("#0ae042", "#fff70b", "#a41fd6")),
                        .package = "monitoreo")
  region <- mo_bbox(-3.0, 36.9, -2.9, 37.0)
  x <- mo_burn_severity(region, "2022-06-01", "2022-08-31", "2022-10-01", "2022-11-30")
  expect_equal(attr(x, "index"), "dNBR")
  skip_if_not_installed("ggplot2")
  p <- mo_plot(x)
  expect_equal(as.character(p$data$what), c("Unburned", "Low severity", "High severity"))
  expect_equal(p$data$colour, c("#0ae042", "#fff70b", "#a41fd6"))
  expect_s3_class(base_plot(x), "mo_result")
  answer <- list(index = "RBR", stats = list(list(region = "fire", mean = 0.2, median = 0.18, std = 0.1, cv = 50,
                                                  p10 = -0.02, p90 = 0.5, min = -0.3, max = 1.1, ha = 20)),
                 title = "Relativized Burn Ratio (RBR)", references = list(), credits = list())
  rbr <- mo_burn_severity(region, "2022-06-01", "2022-08-31", "2022-10-01", "2022-11-30", index = "RBR")
  p <- mo_plot(rbr)
  expect_true(all(c("GeomLinerange", "GeomPoint") %in% geoms(p)))
  expect_equal(ggplot2::get_labs(p)$x, "RBR")
  expect_s3_class(base_plot(rbr), "mo_result")
})

test_that("mo_plot knows a result by its columns, also without its attribute analysis", {
  z <- data.frame(region = "a", date = as.Date("2001-01-01") + 0:1, value = 1:2, reference_mean = 1, z = c(-1, 1))
  expect_equal(result_kind(z), "anomalies")
  expect_equal(result_kind(data.frame(region = "a", class = 1, label = "x", ha = 1, percent = 100)), "area_by_class")
  expect_equal(result_kind(data.frame(region = "a", label = "x", dnbr_min = 0, ha = 1)), "burn_severity")
  expect_null(result_kind(data.frame(region = "a", date = as.Date("2001-01-01"), value = 1)))  # a time series
  skip_if_not_installed("ggplot2")
  expect_equal(rlang::as_label(mo_plot(z)$mapping$y), "z")
})

test_that("mo_sf names the features by their column name, as the files of the other tools", {
  expect_equal(names_column(c("code", "NAME", "name", "geometry")), "name")
  expect_equal(names_column(c("code", "Name", "NAME")), "NAME")
  expect_equal(names_column(c("Name", "geometry")), "Name")
  expect_null(names_column(c("code", "geometry")))
  skip_if_not_installed("sf")
  square <- function(x) sf::st_polygon(list(rbind(c(x, 0), c(x + 1, 0), c(x + 1, 1), c(x, 1), c(x, 0))))
  parcels <- sf::st_sf(code = c("a", "b"), name = c("Lava 2021", "Control"),
                       geometry = sf::st_sfc(square(0), square(2), crs = 4326))
  named <- function(region) {
    vapply(jsonlite::fromJSON(region$geojson, simplifyVector = FALSE)$features, function(f) f$properties$name, "")
  }
  expect_equal(named(mo_sf(parcels)), c("Lava 2021", "Control"))
  expect_equal(named(mo_sf(parcels, "code")), c("a", "b"))
  expect_equal(named(mo_sf(parcels["code"])), c("1", "2"))
})

test_that("the columns of a table are in the order of its help", {
  # the rows of a time series come from Earth Engine with their properties in no order
  rows <- list(list(value = 0.5, n_pixels = 10L, coverage = 1, date = "2017-07-01", n_images = 36L, region = "a", low_coverage = 1L),
               list(value = NULL, n_pixels = 0L, coverage = 0, date = "2018-07-01", n_images = 0L, region = "a"))
  ts <- rows_df(rows, series_columns)
  expect_equal(names(ts), c("region", "date", "value", "n_pixels", "n_images", "coverage", "low_coverage"))
  expect_equal(ts$date, as.Date(c("2017-07-01", "2018-07-01")))
  expect_equal(ts$value, c(0.5, NA))
  expect_equal(names(rows_df(rows[2], c("region", "missing"))), c("region", "value", "n_pixels", "coverage", "date", "n_images"))
  expect_equal(names(rows_df(list(list(b = 1, a = 2)))), c("b", "a"))  # without FIRST, as they come
})

test_that("the search of burnt areas warns of the years that it could not search", {
  skip_if_not(reticulate::py_module_available("monitoreo"), "the Python package monitoreo is not available")
  # the answers of EFFIS faked in Python, as if it had one fire of 2012 in the country and none in its search by place
  py <- reticulate::py_run_string("
from monitoreo import perimeters as _p
_json = _p._json
_shape = {'type': 'Polygon', 'coordinates': [[[-17.3, 28.05], [-17.2, 28.05], [-17.2, 28.12], [-17.3, 28.12], [-17.3, 28.05]]]}
_p._json = lambda url, params=None, days=None: {'results': [{'id': 8639, 'firedate': '2012-08-04T00:00:00', 'area_ha': 2306,
                                                            'country': 'ES', 'shape': _shape}], 'next': None, 'features': []}
")
  on.exit(reticulate::py_run_string("_p._json = _json"))
  garajonay <- mo_bbox(-17.32, 28.07, -17.18, 28.17)
  expect_no_warning(fires <- mo_burnt_areas(garajonay, start = "2012-01-01", end = "2012-12-31"))
  expect_equal(fires$effis_id, 8639)
  expect_null(attr(fires, "warnings"))
  expect_warning(fires <- mo_burnt_areas(garajonay, start = "1995-01-01", end = "2012-12-31"), "only has burnt areas since 2000")
  expect_match(attr(fires, "warnings"), "only has burnt areas since 2000")
  expect_true(length(attr(fires, "references")) > 0)
})
