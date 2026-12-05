# Harmonization of Landsat 5 and 7 with Landsat 8 and 9 in Collection 2

The functions with which MonitorEO turns the surface reflectance of Landsat 5 (TM) and Landsat 7 (ETM+) into that of
Landsat 8 and 9 (OLI) (quality `harmonize`, on by default where it applies; `sensors.HARMONIZE` in the package and
`HARMONIZE` in `gee/core.js`), and how they were obtained.

## Why

The OLI of Landsat 8 and 9 has narrower bands than the TM and the ETM+, so the same surface gives other reflectances
and indices: a series of 1985–2025 has a step in 2013 that a trend takes for a change. Collection 2 Level-2 reduced the
differences but did not remove them. Over Europe, Trevisiol et al. (2024) measured about 0.03 of NDVI between ETM+ and
OLI and about 0.02 between TM and ETM+. Over the United States, Jensen et al. (2026) measured +0.031 between OLI and
ETM+, enough to inflate the trends of greening.

Until v0.3.103, MonitorEO used the ordinary least squares (OLS) functions of ETM+ to OLI of Roy et al. (2016). Those
functions were fitted on data processed before Collection 2 and nobody has validated them on Collection 2. Their
slopes, 0.85 to 0.91, also compress every difference between bands: they raise the NDVI of bare soil, lower that of
dense vegetation and lower the dNBR of a fire by about 15 % (13–17 % in typical examples), even when both images are
TM. These functions are fitted on
Collection 2 instead.

## Method

The method of Roy et al. (2016) on Collection 2 Level-2 surface reflectance (`LANDSAT/LT05/C02/T1_L2`,
`LANDSAT/LE07/C02/T1_L2`, `LANDSAT/LC08/C02/T1_L2`):

- **Pairs one day apart.** Where the swaths of adjacent WRS-2 paths overlap, the satellites of a pair sensed the same
  ground one day apart. ETM+ and OLI: 2013-04-11 to 2016-12-31, before the drift of the orbit of Landsat 7. TM and
  ETM+: 1999-07-01 to 2011-11-18. Only scenes with CLOUD_COVER below 80 %.
- **Points.** 150 random points in each of the 14 biomes of RESOLVE Ecoregions 2017 (Dinerstein et al. 2017), 2100 in
  all (seed 2026; `points.csv`), and at most 60 pairs of each point, chosen at random.
- **Values.** The mean reflectance of the 3 × 3 pixels (90 m) around each point, only where the 9 pixels are clear in
  both images. Clear means QA_PIXEL without fill, dilated cloud, cirrus, cloud, cloud shadow, snow or water, and with
  low cloud and cloud shadow confidence; QA_RADSAT without saturation; reflectance between 0 and 1; no high aerosol
  (OLI) and no haze (SR_ATMOS_OPACITY above 0.3, TM and ETM+). The mean of 3 × 3 pixels softens the misregistration
  between the two images.
- **Screening.** Rows whose blue reflectance differs by more than half of its mean (residual clouds and haze, as Roy
  et al.) are left out, and so are rows whose difference in a band lies more than 4 scaled MAD from its median.
- **Weights.** Each biome weighs its land area, shared equally by its points with data, and each point by its pairs:
  the functions are for an average pixel of the land, not for the clearest places.
- **Functions.** For each band, y = a + b x, by OLS (y on x) and by reduced major axis (RMA; Warton et al. 2006). Both
  sensors carry noise (one day of change, the view angles, the atmosphere, the registration), which biases the slope
  of OLS towards 0; RMA treats both sensors alike.
- **Choice, fixed before the results.** The function chosen is the one whose mean absolute bias over the deciles of
  the NDVI and of the NBR of the held-out points (5-fold cross-validation by point; the deciles of the mean of both
  sensors) is the lowest, or RMA if the difference is below 0.002. Its 95 % intervals come from 300 bootstraps of the
  points.
- **TM.** TM to OLI is the composition of TM to ETM+ and ETM+ to OLI, as Landsat 5 and Landsat 8 never flew together.

Water and snow are not in the sample, so the NDWI and the NDSI (and the SCF, SCD and SMOD) are still not harmonized.

## Files

- `sample_c2.py`: the points and the sample (Google Earth Engine).
- `fit_c2.py`: the fit, the cross-validation and the tables (local, numpy).
- `points.csv`, `points_biome_area.csv`: the points and the land area of each biome (km²).
- `samples.csv.gz`: the sample, one row per pair: the pair of sensors (`pair`), the point and its biome, the two scenes
  (`x_id`, `y_id`), their sun elevation (degrees) and the six reflectances of each (`x_*`: TM or ETM+, `y_*`: ETM+ or
  OLI; reflectance, 1).
- `coefficients.json`, `results.md`: the functions and their validation.

## Reproduce

It computes in Google Earth Engine: with the shared account of MonitorEO (`ee-ugr-default-project`), or with
`--project`.

```bash
PYTHONPATH=src python harmonization/sample_c2.py points --per-biome 150 --out harmonization/points.csv
PYTHONPATH=src python harmonization/sample_c2.py values --points harmonization/points.csv \
  --out harmonization/samples.csv.gz --max-pairs 60 --workers 8
python harmonization/fit_c2.py harmonization/samples.csv.gz harmonization/points_biome_area.csv
```

## Results

All the tables are in `results.md`; the functions, with their 95 % intervals, in `coefficients.json`. RMA was chosen
for both pairs of sensors:

| band | ETM+ to OLI: slope | intercept | TM to ETM+: slope | intercept | TM to OLI: slope | intercept |
|---|---|---|---|---|---|---|
| blue | 0.9663 | −0.0032 | 0.9548 | −0.0007 | 0.9226 | −0.0039 |
| green | 0.9669 | +0.0010 | 0.9337 | −0.0010 | 0.9028 | +0.0000 |
| red | 0.9668 | −0.0013 | 1.0040 | −0.0040 | 0.9707 | −0.0052 |
| nir | 1.0225 | +0.0048 | 1.0012 | −0.0011 | 1.0237 | +0.0037 |
| swir1 | 0.9883 | +0.0018 | 0.9828 | +0.0009 | 0.9713 | +0.0027 |
| swir2 | 0.9710 | +0.0048 | 0.9914 | +0.0005 | 0.9626 | +0.0053 |

`sensors.HARMONIZE` applies ETM+ to OLI to Landsat 7 and TM to OLI to Landsat 5.

**ETM+ and OLI** (6853 pairs at 829 points, held-out points). Without harmonization, the NDVI of OLI is 0.031 higher
than that of ETM+, and its NBR 0.013 higher. With the functions of Roy et al. (2016), the NDVI is still 0.013 higher,
with a bias that grows with the NDVI (−0.012 to +0.032 over its deciles), and the NBR becomes 0.019 higher (up to
+0.062 in its highest decile). With RMA, the bias is −0.0025 for the NDVI and −0.0012 for the NBR, and no decile is
off by more than 0.015. The bias of the NDVI is below 0.011 in every biome (the Mediterranean one: +0.042 without, +0.006
with RMA) and in every year from 2013 to 2016.

**TM and ETM+** (9775 pairs at 891 points). Without harmonization, the NDVI of ETM+ is 0.015 higher than that of TM, a
bias that grows with the NDVI (up to +0.034); with RMA it is −0.0010. The NBR of TM and ETM+ hardly differ (mean
absolute bias over the deciles 0.0031 without harmonization, 0.0037 with RMA).

**Effect on a dNBR.** The slopes of Roy et al. (2016), 0.85 to 0.91, lower the dNBR of a fire seen by TM or ETM+ by
13–17 % in typical examples of high, moderate and low severity; the functions of Collection 2 lower it by 3–5 %, as
their slopes are close to 1 (over a wider range of reflectances before and after a fire, 11–25 % and 2–6 %). These
are examples, not part of `results.md`.

### Limitations

- **The drift of TM.** The difference of the NDVI between ETM+ and TM grows over the years: +0.007 in 1999 and +0.021
  in 2011, without harmonization. One function for the whole period leaves −0.008 in 1999 and +0.004 in 2011. Before
  1999 there is no ETM+ to compare TM with, so the functions are not checked on Landsat 5 from 1984 to 1999.
- **Landsat 7 after 2016.** The sample of ETM+ and OLI ends in 2016, before the drift of the orbit of Landsat 7 (its
  later images come with the quality `landsat7`): the function was not checked on them.
- **The screening of the blue band** removes more pairs of dense vegetation than of bare ground (of ETM+ and OLI,
  about one in five with an NDVI above 0.6, against 3 % below 0.2), as their blue reflectance is low. Without it, the
  slopes move by 0.013 at most.
- **Water and snow** are not in the sample (their QA flags), so the NDWI and the NDSI (and the SCF, SCD and SMOD) are
  not harmonized.
- **Mangroves** have few pairs (37 of ETM+ and OLI, 18 of TM and ETM+).
- **Landsat 9.** Its OLI-2 is taken as the OLI of Landsat 8, which it copies; it was not in the sample.
- **3 × 3 pixels.** The functions were fitted on means of 90 m, which soften the noise of single pixels; they are
  the same for single pixels, but the scatter of single pixels is larger.

## References

- Dinerstein, E., Olson, D., Joshi, A., Vynne, C., Burgess, N. D., Wikramanayake, E., Hahn, N., Palminteri, S.,
  Hedao, P., Noss, R., Hansen, M., Locke, H., Ellis, E. C., Jones, B., Barber, C. V., Hayes, R., Kormos, C., Martin,
  V., Crist, E., et al. (2017). An ecoregion-based approach to protecting half the terrestrial realm. BioScience,
  67(6), 534–545. https://doi.org/10.1093/biosci/bix014
- Jensen, E. R., Brooks, A. C., Albano, C. M., McGwire, K. C., Morton, C., Arab, S., Crawford, C. J., & Huntington,
  J. L. (2026). Cross-sensor differences in Landsat Collection 2 spectral vegetation indices alter environmental
  inference. Environmental Research Letters, 21(23), 234033. https://doi.org/10.1088/1748-9326/aec6b3
- Roy, D. P., Kovalskyy, V., Zhang, H. K., Vermote, E. F., Yan, L., Kumar, S. S., & Egorov, A. (2016).
  Characterization of Landsat-7 to Landsat-8 reflective wavelength and normalized difference vegetation index
  continuity. Remote Sensing of Environment, 185, 57–70. https://doi.org/10.1016/j.rse.2015.12.024
- Trevisiol, F., Mattivi, P., Mandanici, E., & Bitelli, G. (2024). Cross-sensors comparison of popular vegetation
  indexes from Landsat TM, ETM+, OLI, and Sentinel MSI for time-series analysis over Europe. IEEE Transactions on
  Geoscience and Remote Sensing, 62, 1–16. https://doi.org/10.1109/TGRS.2023.3343071
- Warton, D. I., Wright, I. J., Falster, D. S., & Westoby, M. (2006). Bivariate line-fitting methods for allometry.
  Biological Reviews, 81(2), 259–291. https://doi.org/10.1017/S1464793106007007
