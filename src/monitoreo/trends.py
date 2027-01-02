"""Seasonal trends (Mann-Kendall test and Sen's slope) and the comparison of a reference period with another.

Parts of the year: each year of the period gives one value per part of STEP, the METRIC (the mean by default) of the
images of that part in that year:
  monthly  12 parts, the months (January of every year, February of every year, ...): m01 ... m12
  16-day   23 parts of 16 days from 1 January (days of the year 1-16, 17-32, ..., 353-366): p01 ... p23
  annual   1 part, the whole year (or the season of each year): all

The trend of each part is computed on its yearly values (on each pixel, or on a statistic of a region per year):
  n          years with data
  tau        Kendall's tau of the values against the years (-1 to 1): S / (n (n - 1) / 2) (tau-a)
  z          Mann-Kendall Z, normal approximation with the continuity correction (see below), without correction for
             ties: Z = (S - sign(S)) / sqrt(n (n - 1) (2 n + 5) / 18), S = tau n (n - 1) / 2 (the number of pairs of
             years whose values rise minus those whose values fall), Z = 0 when S = 0
  p_value    two-sided p-value of Z, 2 (1 - Phi(|Z|))
  slope      Sen's slope: median of the slopes between pairs of years (units of the variable per year)
  intercept  value of the Sen line in the first year of the period (median of value - slope * (year - first year))
A part needs MIN_YEARS years with data; n is that of each pixel or region (years with data), not the number of
years of the period. A map needs more on each pixel, MIN_YEARS_MAP (8) or, in a period of fewer than 16 years, half of
its years, at least 3 (default_min_years; min_years gives another number): the slope of 2 or 3 years is mostly their
noise, and a few such pixels (a coast, an island) set the range of the colours of the whole map. The years or months
with a gap of the collection (coverage.thin) are left out of every trend.

The continuity correction (as pyMannKendall, Hussain & Mahmud 2019, and recovery_metrics): S takes a
few integer values, and the normal approximation of S without it finds significant trends too often with few years.
Under the null hypothesis (no trend, independent values), the share of the series significant at alpha 0.05 is,
without and with it (exact, all the orders of the values): 8.3 % and 0 % with 4 years, 5.6 % and 1.7 % with 6, 6.1 %
and 3.1 % with 8; from 9 years both are about 4 to 5 %. With it, a trend of 4 years or fewer is never significant at
0.05 (the slope is still given), and the p-values of fewer than about 8 years take very few values, so that the FDR
of a map of so few years finds little.

Serial correlation: yearly values that depend on those of the years before (e.g. a slow recovery of the vegetation)
make the Mann-Kendall test find significant trends too often. TEST chooses the test of each trend (TESTS):
  mk         the Mann-Kendall test above (the default)
  hamed-rao  Hamed & Rao (1998): the variance of S multiplied by n/n*, from the autocorrelation of the ranks of the
             values without their trend (value - slope * year, with Sen's slope; values closer than 1e-6 relative
             are tied, as the slope is rounded):
               n/n* = 1 + 2 / (n (n - 1) (n - 2)) * sum of (n - k) (n - k - 1) (n - k - 2) r_k, lags k = 1 ... n - 3
             with only the significant r_k (|r_k| > 1.96 / sqrt(n), 5 %), as in Yue et al. (2002, eq. 13) and the
             packages modifiedmk and pyMannKendall; z is that of mk divided by sqrt(n/n*), tau is that of mk. An
             estimate n/n* <= 0 (possible with few years) is not used: n/n* = 1 (the test is mk). n_ratio is n/n*.
  mk-ar1     the Mann-Kendall test for years that depend on the one before, a first-order autoregressive process (AR(1)),
             with the same n/n* of Hamed & Rao (1998) from its parameter phi (the correlation between a year and the
             next) alone, instead of from every significant lag. phi comes from the lag-1 autocorrelation r of the
             values (not of their ranks) without their Sen trend, corrected for its bias:
               r = (sum of d(t) d(t + 1) / its m pairs) (n - 1) / sum of d(t)^2, d the values without trend minus their
               mean, over the pairs of years that follow one another (the r_1 below when no year is missing);
               phi = (n r + 2) / (n - 4), between 0 and 0.99, as r is too low by about (2 + 4 phi) / n in the residuals
               of a line (Marriott & Pope 1954; van Giersbergen 2005);
               n/n* as above over every lag, with r_k = (6 / pi) asin(phi^k / 2), the autocorrelation of the ranks of a
               Gaussian AR(1) (Hamed & Rao 1998)
             z is that of mk divided by sqrt(n/n*), tau is that of mk, n_ratio is n/n*. phi is never negative, so that
             p is never below that of mk. It needs 8 years with data (AR1_YEARS), and better 10 or more. The parts are
             published, their combination is of MonitorEO.
  tfpw       trend-free pre-whitening of Yue et al. (2002): the values without their Sen trend,
             X' = value - slope * year; their lag-1 autocorrelation r1; the pre-whitened values Y' = X'(year) - r1 X'(year - 1); the blended
             series Y = Y' + slope * year (one value less: a year needs the year before); tau, z and p_value are those
             of the Mann-Kendall test of Y (n stays the years with data of the values). r1 is the r1 used.
The autocorrelation of lag k is r_k = sum (a(t) - m) (a(t + k) - m) / sum (a(t) - m)^2 over the years t and t + k
with data (m: the mean of the years with data), the estimator of pyMannKendall; the lags are years of the calendar,
so a year without data does not join the years before and after it (with every year, as those packages). The slope
and the intercept are always Sen's, of the values. A correction needs 3 years with data (tfpw: and 2 blended values).
Every row of a trend table gives, whatever TEST, the p-value of mk-ar1 (p_ar1) and phi, and a warning (ar1_warning) names
the trends significant with TEST that are not with mk-ar1: they rest on taking the years as independent. In simulated AR(1)
series of 26 years without a trend, the share significant at 0.05 is, with phi 0 / 0.3 / 0.6: mk 5 / 13 / 29 %, hamed-rao
8 / 16 / 26 %, tfpw 5 / 14 / 35 %, mk-ar1 4 / 6 / 9 %. So hamed-rao and tfpw do not mend mk with the few years of the
satellites (test_warning says it). mk-ar1 pays for it with power (a trend of 2 standard deviations in 26 years with phi
0.15 is found in 63 % of the series instead of 78 %), it takes an abrupt step, whose residuals follow one another, for
autocorrelation (a late step of 5 standard deviations: 12 % instead of 82 %), and with many tied values it is conservative.

Change of the trend within the period (slope_change): one slope over the whole period says nothing about when the change
happened, and a trend that stopped years ago is still significant. With CHANGE_YEARS (20) years with data or more, each row
of a trend table also tests whether the slope is the same all along, as Beaulieu et al. (2024) do with the warming of the
Earth: a continuous line in two parts that meet in a year c, value = a + b (year - first) + d max(year - c, 0), with errors
that follow an AR(1), against a single line. T(c) is the t of d, by generalized least squares, and the statistic is the
largest |T(c)| over every c that leaves CHANGE_SIDE (8) years with data or more up to it and after it. The phi of the errors is
that of the residuals of the two-part line that fits best, r, corrected for its bias in them, which is larger than in those of one line:
  phi = (n r + 4) / (n - 8), between 0 and 0.95 (from simulations of 20 to 42 years)
As c is chosen from the data, the largest |T(c)| does not follow a t (Davies 1987): with the critical value of a year known
beforehand, changes are found too often. p_change comes from its own distribution without any change, simulated (60 000 to 100 000 series of
each length, with phi 0.5, CHANGE_T): it is never given below 0.001. In simulations of 20 to 65 years without a change (with
or without a trend) it is below 0.05 in 1 to 4 % of the series with phi 0 to 0.3, 4 to 5 % with 0.45, 6 to 7 % with 0.6 and 8 to 10 % with 0.75.
With p_change < ALPHA the row has the year c (change_year) and the trend of the years up to it and after it: Sen's slope of each
part (slope_until, slope_since; value_until and value_since, its line in the year c) and its p-value (p_until, p_since), the Mann-Kendall test with the n/n* of mk-ar1 at the phi
above, common to both (each part has too few years to estimate its own). Without it those columns are empty: no year is worth reading.
What it can say, in simulations (standard deviations, SD, of the residuals): a rise of 5 SD in the first 40 % of 42 years that stops then
is found in 99 % of the series with phi 0 and 86 % with 0.3 (of 26 years, 84 and 65 %); one that stops at 70 % of the period, only in 36
and 26 % (11 and 13 %). So a trend without a warning may have stopped in the last years. The year is approximate (80 % within 3 to 7 years of the
real one, and 11 if phi is 0.6 and it stops at 70 %). p_since is a bit optimistic, as the year is chosen: where nothing changes since, it is below 0.05 in 4 to 13 % with phi up to 0.3, and up to 19 % with 0.6. A trend
that slows down to half its rate still has p_since < 0.05 in 55 to 90 % of those found, so no significant trend since is not proof that it stopped. The errors
of an AR(2) with coefficients 0.2 and 0.2 to 0.4 and 0.3 give 6 to 21 % of false changes, and those of phi 0.9, 17 %.
An abrupt step (a fire, a felling, another sensor) is not a change of slope, but near the ends of the series it imitates one: with one of 3 SD
at 20 or 80 % of 42 years p_change is below 0.05 in 75 to 80 % of the series with phi 0 and 50 % with 0.3 (at the middle, 1 %). So a line with one
slope and a jump (STEP_SIDE years or more on each side), which has as many parameters, is also fitted with the same phi, and if
its sum of squares is not larger, step_year has the first year after the jump and the warning says it. That happens in 65 to 95 % of those steps of
3 SD, and also in 12 to 25 % of the rises of 5 SD that stop at 40 % of the period and 30 to 50 % of those that stop at 70 %: it means that the data
cannot tell them apart. See the yearly values, or breaks_map.
The test of Pettitt (1979), the usual one for a change, was discarded: its null hypothesis is that nothing changes, not
that the trend is steady, so that it finds a change in the middle of 98 to 100 % of the straight trends (4 SD), and in 11 to 42 % of the
series without any, with phi 0.3 to 0.6 (Serinaldi & Kilsby 2016). Two halves fixed beforehand give the wrong year.

False discovery rate (FDR): a map of a trend tests one hypothesis on each pixel, so that with ALPHA = 0.05 about 5 %
of the pixels without a trend come out significant. FDR = q (off by default) controls instead the expected share of
false discoveries among the significant pixels with the procedure of Benjamini & Hochberg (1995): with the m p-values
of the pixels of the region in order, p(1) <= ... <= p(m), the threshold is p* = the largest p(i) <= (i / m) q, and the
pixels with p <= p* are significant (none if no p(i) passes). Earth Engine gives p* from a fine cumulative histogram of
the p-values over the region (FDR_BINS bins of log10 p from FDR_LOG_MIN to 0: logarithmic, fine near 0, where p* is):
p* is the upper edge of the last bin whose edge e and count of p-values up to it C pass e <= (C / m) q, which is the p*
of the procedure or a bit smaller (never more significant pixels than the exact one). The values of neighbouring pixels
are correlated (spatial autocorrelation): BH stays valid, or a bit conservative, with that positive dependence, and
Wilks (2016) recommends q = 2 alpha (e.g. 0.10 for alpha 0.05) to keep the power of the test.

Seasonal and regional Kendall tests (trend tables): a common trend of several series, each tested with Mann-Kendall,
whatever TEST: the parts of the year of a region (seasonal Kendall test, Hirsch et al. 1982: monthly or 16-day steps,
the trend of the whole year without the seasonal cycle) or the regions of a part (regional Kendall test, Helsel & Frans
2006: a consistent trend over the features of a region, when none of them alone has enough years). S is the sum of the
S of the series and z = (S - sgn S) / sqrt(variance) (with the correction for continuity of Hirsch et al. 1982). Its
variance is given twice: the sum of the variances of the series (corrected for ties), the test of independent series
(p_independent), and that plus their covariances (p_corrected, Hirsch & Slack 1984, with the estimator of Dietz & Killeen as
they use it with missing years), because the months of a year, or neighbouring regions, are correlated (a dry year
lowers them all) and then the first test finds a common trend too often. The covariances are estimated from the years
themselves: with few years (fewer than about 10) they are noisy, and so is p_corrected. Neither takes into account that
the years depend on the one before: p_ar1 does, p_corrected with its z divided by sqrt(n/n*) of mk-ar1 at the mean phi of
the series (in simulations of 12 months or 4 regions with phi 0.3, 4 to 6 % of false trends instead of 11 to 15 %). The slope is the median of
the slopes between the pairs of years within each series (the seasonal or regional Sen slope).
A common trend can be significant because of one series alone (a region that rises beside another that does not), so
each of those tests comes with the homogeneity test of van Belle & Hughes (1984), whose null hypothesis is that the
series have the same trend: with Z_i = S_i / sqrt(var S_i) (without the correction for continuity, as they do), the
sum of (Z_i - mean Z)^2 is a chi-square of k - 1 degrees of freedom for k series (p_homogeneity). It assumes
independent series: between those that go together (neighbouring regions) it seldom finds a difference, as they share
the noise that it expects between them. p_homogeneity_corrected takes their correlation R (that of the covariances
above) into account: the quadratic form of the contrasts Z_i - Z_1 with their covariance C R C' (the generalized
least squares form of the same statistic, equal to it when R is the identity, with the quadratic form of the
multivariate test of Dietz & Killeen 1981). homogeneous is False when p_homogeneity_corrected < ALPHA (p_homogeneity with fewer than 2 years
per series, when R is badly estimated, or where it cannot be inverted), with a warning. It compares the Z, that is how steady the trends are, not their slopes:
a region with fewer years or more noise has a lower Z with the same slope. Yearly values that depend on those before
make it, as the Mann-Kendall test, find differences too often.

Trends by zones (trend_table with zones: the elevation bands or the land covers of each feature): whether the trend
differs between two zones is not read from their own tests. A significant trend beside one that is not is not a significant
difference (Gelman & Stern 2006): in simulations of three zones with the same trend over 26 years, some were significant
and others not in 25 to 73 % of the cases (trend of 0.05 standard deviations a year, correlation of 0.9 to 0 between the
zones). zone_differences tests it on the difference of the values of both zones in each year (the zone minus the other
one), with TEST and Sen's slope: the variability that they share (a snowy winter in every band) cancels out, as in the
paired trends of Santer et al. (2000), who fit a line instead of Mann-Kendall. Only the years with a value in both zones
count. With k zones there are k (k - 1) / 2 pairs in each part of the year and feature, so p_adjusted corrects their
p-values with Holm (1979), and significant is p_adjusted < ALPHA: in the same simulations some pair of equal trends was
significant in 3 to 4 % of the cases (12 % without the correction). Its limits: years that depend on those before make it
find differences too often (15 % with a lag-1 autocorrelation of 0.3 and 38 % with 0.6; hamed-rao and tfpw do not solve it with 26 years: 17 to
22 % and 37 to 48 %, and hamed-rao gives 12 % without any; with p_ar1_adjusted, the p_ar1 of mk-ar1 corrected with Holm, 7 and 10 %); a difference
that is not significant is not a proof of equal trends; and it is in the units of the variable, so a zone with little snow
can only lose few days. The slope of the difference is near the difference of the slopes, but not equal to it (medians).
The zones under ZONE_MIN_PERCENT of the area of the zones of their feature, or under ZONE_MIN_PIXELS pixels of the map of the
zones, are in the table and not in the pairs (zone_sizes): a land cover of one hectare says little, and each zone more
makes the correction of the other pairs stricter. That minimum is of size alone, fixed beforehand, so that it cannot be
chosen from the p-values (in simulations of 4 zones and 2 tiny ones over 42 years, leaving out these raises the chance of finding
a trend that differs by 0.03 standard deviations a year from 26 to 41 % of the cases, with the same 3.5 % of false differences);
with fewer than two zones above it, all of them are compared.

Trends of a few regions (trend_table with 2 to REGIONS_COMPARED features, as an affected area and its control): the same test of the
yearly difference between each pair of them (region_differences), which compares their slopes. The homogeneity test above compares
the Z: in simulations of 2 regions with the same slope, one of them with 3 times the noise of the other, it found a difference
in 23 % of the cases with 26 years and 68 % with 42 (10 % if both share most of their variation), and the yearly difference in 4 %. So the warning of the homogeneity
test is worded by the yearly difference: they differ, they may differ (significant, but not with mk-ar1: a hint) or it is not shown.

The comparison of periods aligns the values of a reference period and of another one by part (the same month or
16 days, or the year): the mean of the part over the years of each period and their difference (other - reference).

References (monitoreo.references gives them, with those of the data, with each result):
    Mann, H. B. (1945). Nonparametric tests against trend. Econometrica, 13(3), 245–259.
      https://doi.org/10.2307/1907187
    Kendall, M. G. (1938). A new measure of rank correlation. Biometrika, 30(1–2), 81–93.
      https://doi.org/10.1093/biomet/30.1-2.81
    Sen, P. K. (1968). Estimates of the regression coefficient based on Kendall's tau. Journal of the American
      Statistical Association, 63(324), 1379–1389. https://doi.org/10.1080/01621459.1968.10480934
    Hamed, K. H., & Rao, A. R. (1998). A modified Mann-Kendall trend test for autocorrelated data. Journal of
      Hydrology, 204(1–4), 182–196. https://doi.org/10.1016/S0022-1694(97)00125-X
    Yue, S., Pilon, P., Phinney, B., & Cavadias, G. (2002). The influence of autocorrelation on the ability to detect
      trend in hydrological series. Hydrological Processes, 16(9), 1807–1829. https://doi.org/10.1002/hyp.1095
    Hussain, M. M., & Mahmud, I. (2019). pyMannKendall: A python package for non parametric Mann Kendall family of
      trend tests. Journal of Open Source Software, 4(39), 1556. https://doi.org/10.21105/joss.01556
    Hirsch, R. M., Slack, J. R., & Smith, R. A. (1982). Techniques of trend analysis for monthly water quality data.
      Water Resources Research, 18(1), 107–121. https://doi.org/10.1029/WR018i001p00107
    Hirsch, R. M., & Slack, J. R. (1984). A nonparametric trend test for seasonal data with serial dependence. Water
      Resources Research, 20(6), 727–732. https://doi.org/10.1029/WR020i006p00727
    Helsel, D. R., & Frans, L. M. (2006). Regional Kendall test for trend. Environmental Science & Technology, 40(13),
      4066–4073. https://doi.org/10.1021/es051650b
    Marriott, F. H. C., & Pope, J. A. (1954). Bias in the estimation of autocorrelations. Biometrika, 41(3–4), 390–402.
      https://doi.org/10.1093/biomet/41.3-4.390
    van Giersbergen, N. P. A. (2005). On the effect of deterministic terms on the bias in stable AR models. Economics
      Letters, 89(1), 75–82. https://doi.org/10.1016/j.econlet.2005.05.013
    van Belle, G., & Hughes, J. P. (1984). Nonparametric tests for trend in water quality. Water Resources Research,
      20(1), 127–136. https://doi.org/10.1029/WR020i001p00127
    Dietz, E. J., & Killeen, T. J. (1981). A nonparametric multivariate test for monotone trend with pharmaceutical
      applications. Journal of the American Statistical Association, 76(373), 169–174.
      https://doi.org/10.1080/01621459.1981.10477624
    Beaulieu, C., Gallagher, C., Killick, R., Lund, R., & Shi, X. (2024). A recent surge in global warming is not
      detectable yet. Communications Earth & Environment, 5, 576. https://doi.org/10.1038/s43247-024-01711-1
    Davies, R. B. (1987). Hypothesis testing when a nuisance parameter is present only under the alternative.
      Biometrika, 74(1), 33–43. https://doi.org/10.1093/biomet/74.1.33
    Pettitt, A. N. (1979). A non-parametric approach to the change-point problem. Journal of the Royal Statistical
      Society: Series C (Applied Statistics), 28(2), 126–135. https://doi.org/10.2307/2346729
    Serinaldi, F., & Kilsby, C. G. (2016). The importance of prewhitening in change point analysis under persistence.
      Stochastic Environmental Research and Risk Assessment, 30(2), 763–777. https://doi.org/10.1007/s00477-015-1041-5
    Gelman, A., & Stern, H. (2006). The difference between "significant" and "not significant" is not itself
      statistically significant. The American Statistician, 60(4), 328–331. https://doi.org/10.1198/000313006X152649
    Santer, B. D., Wigley, T. M. L., Boyle, J. S., Gaffen, D. J., Hnilo, J. J., Nychka, D., Parker, D. E., & Taylor,
      K. E. (2000). Statistical significance of trends and trend differences in layer-average atmospheric temperature
      time series. Journal of Geophysical Research: Atmospheres, 105(D6), 7337–7356.
      https://doi.org/10.1029/1999JD901105
    Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, 6(2),
      65–70. https://www.jstor.org/stable/4615733
    Benjamini, Y., & Hochberg, Y. (1995). Controlling the false discovery rate: A practical and powerful approach to
      multiple testing. Journal of the Royal Statistical Society: Series B (Methodological), 57(1), 289–300.
      https://doi.org/10.1111/j.2517-6161.1995.tb02031.x
    Wilks, D. S. (2016). "The stippling shows statistically significant grid points": How research results are
      routinely overstated and overinterpreted, and what to do about it. Bulletin of the American Meteorological
      Society, 97(12), 2263–2273. https://doi.org/10.1175/BAMS-D-15-00267.1
"""

import calendar
import datetime as dt
import importlib
import math
import statistics

import ee

from . import composite, coverage
from . import variable as variables

STEPS = ('monthly', '16-day', 'annual')
OUTPUTS = ('slope', 'tau', 'z', 'p_value', 'intercept', 'n')
MIN_YEARS = 2
MIN_YEARS_MAP = 8  # those of each pixel of a map (see default_min_years): the normal approximation of Mann-Kendall needs them
TESTS = ('mk', 'mk-ar1', 'hamed-rao', 'tfpw')
TEST_NAMES = {'mk': 'Mann-Kendall', 'mk-ar1': 'Mann-Kendall corrected for the first-order autocorrelation of the years (MK-AR1)',
              'hamed-rao': 'Mann-Kendall modified by Hamed and Rao (1998)',
              'tfpw': 'Mann-Kendall with trend-free pre-whitening (Yue et al. 2002)'}
TEST_SHORT = {'mk': 'Mann-Kendall', 'mk-ar1': 'MK-AR1', 'hamed-rao': 'Hamed-Rao', 'tfpw': 'TFPW'}
Z_LAG = 1.96  # the bound of a significant autocorrelation of the ranks (Hamed-Rao): 1.96 / sqrt(n), 5 %
AR1_YEARS = 8  # years with data that mk-ar1 needs: with r = 0, phi is 2 / (n - 4), 0.99 with 5 or 6 years and 0.5 with 8
AR1_MAX = 0.99  # the highest phi of mk-ar1
LIBERAL = {'mk': 13, 'mk-ar1': 6, 'hamed-rao': 16, 'tfpw': 14}  # % of false trends at 0.05, 26 years of an AR(1) with phi 0.3 (test_warning)
AR1_HIGH = 0.6  # estimated phi over which ar1_warning says that mk-ar1 falls short too if the real one is as high (in simulations of
# 26 years, 9 % of false trends at a real phi of 0.6, 12 % at 0.8). A low estimate does not rule it out: with a real phi of 0.6, few
# of the false trends have an estimated one over it
CHANGE_YEARS = 20  # years with data that the test of a change of slope needs (slope_change)
CHANGE_SIDE = 8  # and those on each side of the change, as mk-ar1
CHANGE_MAX = 0.95  # the highest phi of that test
STEP_SIDE = 3  # years with data on each side of the abrupt step that is compared with it
CHANGE_P = (0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001)
# the largest |T(c)| of slope_change that series of N years without a change, of an AR(1) with phi 0.5, exceed with each
# probability of CHANGE_P (simulations; between two N, interpolated in 1 / N)
CHANGE_T = {20: (0.97, 1.7, 2.34, 3.03, 3.91, 4.57, 5.22, 6.05, 6.58),
            22: (1.04, 1.78, 2.41, 3.07, 3.93, 4.58, 5.31, 6.11, 6.89),
            25: (1.12, 1.86, 2.48, 3.1, 3.95, 4.61, 5.24, 6.05, 6.7),
            30: (1.19, 1.93, 2.5, 3.08, 3.84, 4.44, 5.03, 5.77, 6.35),
            40: (1.28, 1.98, 2.5, 3.02, 3.68, 4.2, 4.71, 5.4, 5.96),
            55: (1.35, 2.01, 2.47, 2.91, 3.52, 3.97, 4.39, 4.93, 5.4),
            80: (1.43, 2.06, 2.46, 2.85, 3.34, 3.69, 4.03, 4.5, 4.81),
            110: (1.48, 2.08, 2.46, 2.81, 3.26, 3.58, 3.88, 4.32, 4.63)}
TIE = 1e-6  # values without their trend that differ by less than TIE (relative) are tied (rounding of the slope and
# the float32 values of Earth Engine)
FDR_BINS = 1200  # bins of log10 p for the threshold of Benjamini-Hochberg: 100 per decade, 2.3 % of p wide each
FDR_LOG_MIN = -12  # the p-values below 1e-12 go in the first bin (they are all significant for any q above ~1e-9)
# the pixels of the threshold of a map of tiles (trend_map, the Earth Engine app): every pixel of the data of a region
# with FDR_PIXELS or fewer, else those under FDR_POINTS random points, at the scale of the data (Earth Engine computes
# the trend only around the points, not over the whole region): never the p-values of bigger pixels, which Earth
# Engine would compute from the inputs averaged over them (their pyramids), nor averages of p-values; a GeoTIFF takes
# every pixel of its grid
FDR_PIXELS = 250_000
FDR_POINTS = 20_000
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
          'November', 'December']
DIVERGING = ['a50026', 'd73027', 'f46d43', 'fdae61', 'fee08b', 'ffffbf', 'd9ef8b', 'a6d96a', '66bd63', '1a9850',
             '006837']  # decrease (red) to increase (green)
# the changes of a temperature: decrease (blue, cooler) to increase (red, warmer), the ramp of the LST of the catalog
DIVERGING_TEMPERATURE = ['053061', '2166ac', '4393c3', '92c5de', 'd1e5f0', 'f7f7f7', 'fddbc7', 'f4a582', 'd6604d',
                         'b2182b', '67001f']
# those of the aerosols, the albedo and the clouds: more of them is neither better nor worse in itself, so neither the red nor the
# green of the others: from purple (less) to orange (more), the ramp PuOr of ColorBrewer, reversed (safe for colour
# blindness)
DIVERGING_NEUTRAL = ['2d004b', '542788', '8073ac', 'b2abd2', 'd8daeb', 'f7f7f7', 'fee0b6', 'fdb863', 'e08214',
                     'b35806', '7f3b08']
NEUTRAL = ('ARSL', 'ALBEDO', 'CF')  # the variables of the catalog that take it
# those of the chlorophyll of the water: more of it is not better (a lagoon that turns green), so from blue (less) to
# brown (more), the blue half of the ramp RdBu and the brown one of BrBG of ColorBrewer (both safe for colour blindness)
DIVERGING_CHLOROPHYLL = ['053061', '2166ac', '4393c3', '92c5de', 'd1e5f0', 'f5f5f5', 'f6e8c3', 'dfc27d', 'bf812d',
                         '8c510a', '543005']
CHLOROPHYLL = ('NDCI', 'CHL-A')  # the variables of the catalog that take it
SIGNS = ('8c510a', '01665e')  # the bars of the anomalies below and above 0 of the other variables (brown, green)
TEMPERATURES = ('LST', 'LST_NIGHT', 'TMEAN', 'TMIN', 'TMAX')  # the variables of the catalog that take it
TEMPERATURE_UNITS = ('°c', 'degc', 'celsius', 'degree_celsius', 'degrees_celsius', 'k', 'kelvin')  # and the data by their ID
P_VALUE = ['0571b0', '92c5de', 'f7f7f7']  # significant (blue) to not (white)
YEARS = ['fde725', '5ec962', '21918c', '3b528b', '440154']


def _check(step):
	if step not in STEPS:
		raise ValueError(f"unknown step {step} for trends and comparisons: use {', '.join(STEPS)}")


def check_test(test):
	"""TEST ('mk' when None), or a ValueError if it is not one of TESTS."""
	test = 'mk' if test in (None, '') else str(test).lower()
	if test not in TESTS:
		raise ValueError(f"unknown trend test {test}: use {', '.join(TESTS)}")
	return test


def test_note(test, sep=', '):
	"""'' for the Mann-Kendall test, else SEP and the short name of TEST (for titles)."""
	test = check_test(test)
	return '' if test == 'mk' else f'{sep}{TEST_SHORT[test]} test'


def parts(step):
	"""Parts of STEP: 1-12 (monthly), 1-23 (16-day) or [0] (annual)."""
	_check(step)
	return list(range(1, 13)) if step == 'monthly' else list(range(1, 24)) if step == '16-day' else [0]


def part_key(step, part):
	"""Short name of a part: m01, p01, all."""
	return f'm{part:02d}' if step == 'monthly' else f'p{part:02d}' if step == '16-day' else 'all'


def part_label(step, part):
	"""Name of a part for people: 'July', 'days 177-192', 'year'."""
	if step == 'monthly':
		return MONTHS[part - 1]
	if step == '16-day':
		first = (part - 1) * 16 + 1
		return f'days {first}-{min(first + 15, 366)}'
	return 'year'


def part_of(step, day):
	"""Part of the year of the date DAY."""
	if step == 'monthly':
		return day.month
	if step == '16-day':
		return (day.timetuple().tm_yday - 1) // 16 + 1
	return 0


def _part_span(step, part, year):
	"""(first day, day after the last) of a part in YEAR."""
	if step == 'monthly':
		last = calendar.monthrange(year, part)[1]
		return dt.date(year, part, 1), dt.date(year, part, last) + dt.timedelta(days=1)
	if step == '16-day':
		first = dt.date(year, 1, 1) + dt.timedelta(days=(part - 1) * 16)
		return first, min(first + dt.timedelta(days=16), dt.date(year + 1, 1, 1))
	return dt.date(year, 1, 1), dt.date(year + 1, 1, 1)


def seasonal_bins(spec, step):
	"""[(part, year, first day, day after the last)] ('YYYY-MM-DD') of the parts of every year of the period (and
	season) of SPEC. The year of a season that crosses the new year is that in which it starts."""
	_check(step)
	out = []
	for year, ws, we in composite.windows(spec['period'], spec['season']):
		if step == 'annual':
			out.append((0, year, ws.isoformat(), we.isoformat()))
			continue
		for y in range(ws.year, we.year + 1):
			for u in parts(step):
				a, b = _part_span(step, u, y)
				a, b = max(a, ws), min(b, we)
				if a < b:
					out.append((u, year, a.isoformat(), b.isoformat()))
	return out


# Trends on each pixel -----------------------------------------------------------------------------------------------

def _yearly_images(spec, region, res, step, part, metric):
	"""[(year, image 'value': METRIC of the images of PART in that year, masked if it has none)], by year."""
	spec = variables.with_metric(spec, metric)
	col = variables.collection(spec, region, res)
	composite.check_metric(metric)
	variables.check_step(spec, step, metric)  # the snow melt-out day: one per year
	bins = [(year, a, b) for u, year, a, b in seasonal_bins(spec, step) if u == part]
	if not bins:
		raise ValueError(f'the period has no {part_label(step, part)}')
	left = coverage.partial_sums(spec, [(a, b) for _, a, b in bins], metric, left_out=True, step=step)
	every = variables.unfiltered(spec, region, res)
	coverage.filtered_warning(spec, every is not None)
	out = [(year, variables.step_image(spec, col, a, b, every, gaps=True)) for year, a, b in bins if (a, b) not in left]
	if not out:
		raise ValueError(f'the period has no {part_label(step, part)} with data in all its days')
	return out


def _deseasonalized_images(spec, region, res, metric):
	"""[(year, image 'value')] as deseasonalized_years computes the yearly values of a region, on each pixel: the
	METRIC of the images of each month of each year; the mean of each month over the years (the climatology); and for
	each year the mean of those of the months with a value plus the mean of the anomalies of its months with a value
	(each against its own mean), masked where the year has fewer months with a value than half of the months with a
	value in any year (rounded up)."""
	spec = variables.with_metric(spec, metric)
	col = variables.collection(spec, region, res)
	composite.check_metric(metric)
	variables.check_step(spec, 'monthly', metric)  # the snow melt-out day: one per year, not one per month
	monthly = {}
	bins = seasonal_bins(spec, 'monthly')
	left = coverage.partial_sums(spec, [(a, b) for _, _, a, b in bins], metric, left_out=True, step='monthly')
	every = variables.unfiltered(spec, region, res)
	coverage.filtered_warning(spec, every is not None)
	for u, year, a, b in bins:
		if (a, b) in left:
			continue
		monthly.setdefault(year, {})[u] = variables.step_image(spec, col, a, b, every, gaps=True).rename('value').toDouble()
	if not monthly:
		raise ValueError('the period has no month')
	months = sorted({u for parts_ in monthly.values() for u in parts_})
	clim = {u: ee.ImageCollection.fromImages([parts_[u] for parts_ in monthly.values() if u in parts_]).mean()
	        .rename('value') for u in months}
	means = ee.ImageCollection.fromImages(list(clim.values()))
	base = means.mean().rename('value')
	need = means.count().rename('value').toDouble().divide(2).ceil()  # 9 months: 5
	out = []
	for year, parts_ in sorted(monthly.items()):
		anomalies = ee.ImageCollection.fromImages([img.subtract(clim[u]).rename('value') for u, img in sorted(parts_.items())])
		value = base.add(anomalies.mean().rename('value'))
		out.append((year, value.updateMask(anomalies.count().rename('value').gte(need)).rename('value')))
	return out


def _with_years(images):
	return ee.ImageCollection.fromImages(
		[ee.Image.constant(year).toFloat().rename('t').updateMask(value.mask()).addBands(value) for year, value in images])


def yearly_collection(spec, region, res, step, part, metric='mean'):
	"""ee.ImageCollection, in the order of the years, of images with the bands 't' (the year) and 'value' (METRIC
	of the images of PART in that year, masked if it has none)."""
	return _with_years(_yearly_images(spec, region, res, step, part, metric))


def _s_image(series):
	"""Image S of Mann-Kendall of SERIES ({year: image of the value}): over every pair of years with data, +1 where
	the later value is higher, -1 where it is lower, 0 where they are equal (exact ties). Counted pair by pair, not from
	the tau of Earth Engine (ee.Reducer.kendallsCorrelation), which is tau-b: with ties it is higher than S / (n (n -
	1) / 2), and the Z of tau-b in the formula of S found trends too often in variables with tied values (days,
	counts, classes); the trends of a series (mann_kendall) count S in the same way."""
	years = sorted(series)
	return _sum([series[b].subtract(series[a]).signum() for i, a in enumerate(years) for b in years[i + 1:]])


def _tau_of(s, n):
	"""Kendall's tau of the images S and N (years): S / (n (n - 1) / 2), as in the trends of a series (tau-a);
	masked with fewer than 2 years."""
	return s.divide(n.multiply(n.subtract(1)).divide(2)).updateMask(n.gte(2))


def _z_of(s, n):
	"""Mann-Kendall Z of the images S and N (years), with the continuity correction: (S - sign(S)) / sqrt(n (n - 1)
	(2 n + 5) / 18) (0 when |S| <= 1); masked with fewer than 2 years."""
	sd = n.multiply(n.subtract(1)).multiply(n.multiply(2).add(5)).divide(18).sqrt()
	return s.abs().subtract(1).max(0).multiply(s.gte(0).multiply(2).subtract(1)).divide(sd).updateMask(n.gte(2))


def _sum(images):
	return ee.ImageCollection.fromImages([i.unmask(0) for i in images]).sum() if images else ee.Image.constant(0)


def _lag_r(series, k, mean, den):
	"""Image of the autocorrelation of lag K (years) of SERIES ({year: image}): sum (a(t) - mean) (a(t + k) -
	mean) over the years t and t + k with data / DEN (0 where DEN is 0)."""
	num = _sum([series[t].subtract(mean).multiply(series[t + k].subtract(mean)) for t in series if t + k in series])
	return num.divide(den).where(den.eq(0), 0)


def _hamed_rao_image(series, slope, n, first):
	"""Image n/n* of Hamed & Rao (1998) of SERIES ({year: image of the value}), with the image SLOPE (Sen) and N
	(years with data), the years counted from FIRST; see the docstring of the module."""
	detrended = {t: v.subtract(slope.multiply(t - first)) for t, v in series.items()}
	ranks = {}
	for t, d in detrended.items():  # 1 + the values below + half the others tied with it (ties: the mean rank)
		below = []
		for u, o in detrended.items():
			if u != t:
				tied = o.subtract(d).abs().lte(o.abs().add(d.abs()).multiply(TIE))
				below.append(o.lt(d).And(tied.Not()).add(tied.multiply(0.5)))
		ranks[t] = _sum(below).add(1).updateMask(d.mask())
	mean = n.add(1).divide(2)
	den = _sum([r.subtract(mean).pow(2) for r in ranks.values()])
	years = sorted(series)
	total = ee.Image.constant(0)
	bound = ee.Image.constant(Z_LAG).divide(n.sqrt())
	for k in range(1, years[-1] - years[0] + 1):
		r = _lag_r(ranks, k, mean, den)
		weight = n.subtract(k).multiply(n.subtract(k + 1)).multiply(n.subtract(k + 2))
		use = r.abs().gt(bound).And(n.gte(k + 3))  # significant, and a lag of 1 ... n - 3
		total = total.add(weight.multiply(r).multiply(use))
	ratio = total.multiply(2).divide(n.multiply(n.subtract(1)).multiply(n.subtract(2))).add(1)
	return ratio.where(ratio.lte(0).Or(n.lt(3)), 1)


def _ar1_image(series, slope, n, first):
	"""Image n/n* of the test mk-ar1 of SERIES ({year: image of the value}), with the image SLOPE (Sen) and N (years with
	data), the years counted from FIRST; see ar1_ratio, of which it is the twin on each pixel."""
	detrended = {t: v.subtract(slope.multiply(t - first)) for t, v in series.items()}
	mean = _sum(list(detrended.values())).divide(n)
	den = _sum([d.subtract(mean).pow(2) for d in detrended.values()])
	top = ee.ImageCollection.fromImages([v.abs().rename('value') for v in series.values()]).max()
	pairs = _sum([d.mask().And(detrended[t + 1].mask()) for t, d in detrended.items() if t + 1 in detrended])
	r = _lag_r(detrended, 1, mean, den).multiply(n.subtract(1)).divide(pairs.max(1))
	r = r.where(den.lte(top.multiply(TIE).pow(2).multiply(n)), 0)  # all on the line: what is left is rounding
	phi = r.multiply(n).add(2).divide(n.subtract(4).max(1)).max(0).min(AR1_MAX)
	total, power = ee.Image.constant(0).toDouble(), ee.Image.constant(1).toDouble()
	for k in range(1, len(series) - 2):
		power = power.multiply(phi)
		weight = n.subtract(k).multiply(n.subtract(k + 1)).multiply(n.subtract(k + 2)).multiply(n.gte(k + 3))
		total = total.add(weight.multiply(power.divide(2).asin()))
	return total.multiply(12 / math.pi).divide(n.multiply(n.subtract(1)).multiply(n.subtract(2))).add(1)


def _tfpw_images(series, slope, n, first):
	"""([(year, image of the blended value Y)], image r1) of the trend-free pre-whitening of Yue et al. (2002) of
	SERIES ({year: image of the value}), with the image SLOPE (Sen) and N (years with data), the years counted from
	FIRST."""
	detrended = {t: v.subtract(slope.multiply(t - first)) for t, v in series.items()}
	mean = _sum(list(detrended.values())).divide(n)
	den = _sum([d.subtract(mean).pow(2) for d in detrended.values()])
	r1 = _lag_r(detrended, 1, mean, den)
	blended = [(t, d.subtract(detrended[t - 1].multiply(r1)).add(slope.multiply(t - first)).rename('value'))
	           for t, d in sorted(detrended.items()) if t - 1 in detrended]
	return blended, r1


def years_of(spec, step='annual', part=0, left=(), deseasonalize=False):
	"""The years of the period (and season) of SPEC with PART of STEP in the dates of its data (coverage.in_dates), without
	the steps LEFT out (their first days): the most that a pixel of its trend can have. With DESEASONALIZE, those with half
	of the months."""
	units, years = set(), {}
	for u, year, a, b in seasonal_bins(spec, 'monthly' if deseasonalize else step):
		if deseasonalize or u == part:
			units.add(u)
			if a not in left and coverage.in_dates(spec, a, b):
				years.setdefault(year, set()).add(u)
	need = math.ceil(len(units) / 2) if deseasonalize else 1
	return sum(len(got) >= need for got in years.values())


def default_min_years(years):
	"""The years with a value that each pixel of the map of a trend needs by default, in a period of YEARS years:
	MIN_YEARS_MAP or half of them (rounded up), the smaller, but at least 3 (all of them in a period of 2 years)."""
	return max(min(MIN_YEARS_MAP, math.ceil(years / 2)), min(3, years), MIN_YEARS)


def check_min_years(min_years, years):
	"""MIN_YEARS of a map of a trend over YEARS years, as a whole number from MIN_YEARS to YEARS; None: the default
	(default_min_years)."""
	if min_years is None or min_years == '':
		return default_min_years(years)
	try:
		n = float(min_years)
	except (TypeError, ValueError):
		n = None
	if n is None or isinstance(min_years, bool) or not math.isfinite(n) or n != int(n) or n < MIN_YEARS:
		raise ValueError(f'min_years is the years with data that each pixel needs, a whole number from {MIN_YEARS} on, not '
		                 f'{min_years!r}')
	if n > max(years, MIN_YEARS):
		raise ValueError(f'min_years {int(n)}: the period has {years} years with data, so no pixel would have a trend')
	return int(n)


def few_years(img, geometry, scale, min_years, grid=None, sample=None):
	"""How many pixels of IMG (trend_image with min_years 1) have a value in fewer than MIN_YEARS years over GEOMETRY:
	{'min_years', 'left_out' (those with some year, but fewer), 'm' (those with some year), 'scale' and, with SAMPLE,
	'sampled'}; the pixels as those of fdr_histogram (every pixel of SCALE, those of GRID, or under SAMPLE points)."""
	n = img.select('n')
	n = n.updateMask(n.gt(0))
	bands = ee.Image.cat([n.lt(min_years).rename('left_out'), n.gt(0).rename('m')]).toFloat()
	if sample:
		points = ee.FeatureCollection.randomPoints(region=geometry, points=int(sample), seed=0, maxError=1)
		got = bands.sampleRegions(collection=points, scale=scale, geometries=False, tileScale=4).reduceColumns(
			ee.Reducer.sum().repeat(2), ['left_out', 'm']).getInfo()
		left_out, m = got.get('sum') or [0, 0]
	else:
		where = {'crs': grid.crs, 'crsTransform': [grid.res, 0, grid.xmin, 0, -grid.res, grid.ymax]} if grid else \
			{'scale': scale}
		got = bands.reduceRegion(reducer=ee.Reducer.sum().unweighted(), geometry=geometry, maxPixels=1e13, tileScale=4,
		                         **where).getInfo()
		left_out, m = got.get('left_out'), got.get('m')
	return {'min_years': min_years, 'left_out': int(round(left_out or 0)), 'm': int(round(m or 0)), 'scale': scale,
	        **({'sampled': True} if sample else {})}


SHORT_TREND = 5  # years: with fewer, |Z| never reaches 1.96 (4 values always rising: Z 1.70, p 0.09)


def short_text(years):
	"""The warning of the map of a trend whose pixels can have fewer than SHORT_TREND years, YEARS, or None."""
	if years >= SHORT_TREND:
		return None
	return (f'The trend has at most {years} years with data: the slope of so few years is mostly noise, and the Mann-Kendall test '
	        f'cannot find it significant (p < 0.05) with fewer than {SHORT_TREND}, however strong it is. Choose a longer period.')


def few_years_text(info, years):
	"""The warning of a map of a trend over YEARS years that leaves out pixels with few of them, from INFO (few_years;
	without left_out when they were not counted), or None if it leaves out none."""
	k, left = info['min_years'], info.get('left_out')
	why = (f'the slope of few years is mostly noise, and it stretches the colours of a map. min_years changes that number '
	       f'(it is {k})')
	if left is None:
		return f'The pixels with a value in fewer than {k} of the {years} years with data, if any, are left out (not counted): {why}.'
	if not left:
		return None
	of = f"{info['m']} pixels with data{' under random points of the region' if info.get('sampled') else ''}"
	share = 100 * left / info['m']
	return (f"{left} of the {of} ({'less than 0.1' if share < 0.1 else f'{share:.1f}'} %) have a value in fewer than {k} of "
	        f'the {years} years with data and are left out: {why}.')


def trend_image(spec, region, res, step='annual', part=0, metric='mean', min_years=None, test='mk',
                deseasonalize=False):
	"""ee.Image with the bands of OUTPUTS (see the docstring of the module) of the trend of PART of STEP of the
	variable SPEC over REGION, on pixels of RES metres, with the trend test TEST (TESTS); masked where there are
	fewer than MIN_YEARS years (default: default_min_years of those of the period). DESEASONALIZE (STEP 'annual'): the
	value of each year on each pixel from its monthly anomalies, every month weighing the same (see
	_deseasonalized_images), as trend_table with deseasonalize."""
	test = check_test(test)
	check_deseasonalize(deseasonalize, step)
	years = years_of(spec, step, part, deseasonalize=deseasonalize)
	if test == 'mk-ar1' and years < AR1_YEARS:
		raise ValueError(f'the test mk-ar1 needs {AR1_YEARS} years with data, and the period has {years}: use the test mk or a longer period')
	images = (_deseasonalized_images(spec, region, res, metric) if deseasonalize else
	          _yearly_images(spec, region, res, step, part, metric))
	col = _with_years(images)
	first = float(composite.windows(spec['period'], spec['season'])[0][0])
	n = col.select('value').count().toDouble().rename('n')  # a double: (n + 1) / 2 and 9 n (n - 1) / ... not truncated
	sen = col.select(['t', 'value']).reduce(ee.Reducer.sensSlope())
	slope = sen.select('slope')
	series = {year: value.rename('value').toDouble() for year, value in images}
	y0 = images[0][0]
	if test == 'tfpw':
		blended, _ = _tfpw_images(series, slope, n, y0)
		if blended:
			nb = _with_years(blended).select('value').count().toDouble()
			sb = _s_image({year: value.rename('value').toDouble() for year, value in blended})
			tau = _tau_of(sb, nb)
			z = _z_of(sb, nb).updateMask(nb.gte(2).And(n.gte(3)))
		else:  # a single year: no blended values
			tau = z = ee.Image.constant(0).toDouble().updateMask(0)
		tau = tau.updateMask(z.mask())
	else:
		s = _s_image(series)
		tau = _tau_of(s, n)
		z = _z_of(s, n)
		if test == 'hamed-rao':
			z = z.divide(_hamed_rao_image(series, slope, n, y0).sqrt()).updateMask(n.gte(3))
			tau = tau.updateMask(n.gte(3))
		elif test == 'mk-ar1':
			z = z.divide(_ar1_image(series, slope, n, y0).sqrt()).updateMask(n.gte(AR1_YEARS))
			tau = tau.updateMask(n.gte(AR1_YEARS))
	p = ee.Image.constant(1).subtract(z.abs().divide(math.sqrt(2)).erf())
	intercept = sen.select('offset').add(slope.multiply(first))
	out = ee.Image.cat([slope, tau, z, p, intercept, n.toFloat()]).rename(list(OUTPUTS))
	return out.updateMask(n.gte(default_min_years(years_of(spec, step, part)) if min_years is None else min_years))


def check_deseasonalize(deseasonalize, step):
	"""Refuses DESEASONALIZE with a STEP other than 'annual' (before Earth Engine)."""
	if deseasonalize and step != 'annual':
		raise ValueError("deseasonalize is for step 'annual' (the year from its months); the monthly and 16-day steps "
		                 'already compare each part of the year with itself')


def check_fdr(fdr, alpha=None):
	"""FDR as a float in (0, 1), or None (off); refused with ALPHA (two thresholds of the same p-values)."""
	if fdr is None or fdr is False:
		return None
	try:
		q = float(fdr)
	except (TypeError, ValueError):
		raise ValueError(f'fdr must be a number between 0 and 1 (e.g. 0.1), not {fdr!r}') from None
	if not 0 < q < 1:
		raise ValueError(f'fdr must be between 0 and 1 (e.g. 0.1; Wilks 2016: q = 2 alpha), not {fdr!r}')
	if alpha:
		raise ValueError('give alpha (the pixels with p < alpha) or fdr (the false discovery rate of Benjamini-Hochberg), '
		                 'not both')
	return q


def fdr_edges(bins=FDR_BINS, log_min=FDR_LOG_MIN):
	"""The upper edges of the bins of log10 p of the histogram of FDR (see the module), as p-values (the last one 1)."""
	return [10 ** (log_min + (k + 1) * (-log_min) / bins) for k in range(bins)]


def bh_threshold(counts, q, bins=FDR_BINS, log_min=FDR_LOG_MIN):
	"""The threshold p* of Benjamini-Hochberg at the false discovery rate Q from COUNTS, the p-values of the pixels in
	each bin of log10 p (see the module and fdr_histogram). Returns {'q', 'p_star', 'm', 'significant'}: p* (0 when
	no p-value passes, None without pixels), m (the p-values, pixels of the region with a trend) and the number of
	pixels with p <= p*; when no p-value passes, also 'min_q', the smallest rate at which some would (the smallest
	adjusted p-value of the procedure, p(k) m / k; None if only a rate of 1), and 'min_p', the smallest p-value: both
	rounded up to 3 digits (round_up)."""
	counts = [int(round(c or 0)) for c in counts]
	if len(counts) != bins:
		raise ValueError(f'the histogram of the p-values has {len(counts)} bins, not {bins}')
	m = sum(counts)
	if not m:
		return {'q': q, 'p_star': None, 'm': 0, 'significant': 0}
	p_star, significant, cumulative = 0.0, 0, 0
	for edge, c in zip(fdr_edges(bins, log_min), counts):
		cumulative += c
		# the largest such edge (a bin without p-values adds no discovery); the margin, for the rounding of the products:
		# with q = min_q (_smallest) some pass
		if c and edge * m <= q * cumulative * (1 + 1e-12):
			p_star, significant = edge, cumulative
	return {'q': q, 'p_star': p_star, 'm': m, 'significant': significant,
	        **({} if significant else _smallest(counts, fdr_edges(bins, log_min)))}


def round_up(x, digits=3):
	"""X (above 0) with DIGITS significant digits, never below it: a rate or a p-value to give as a threshold that has to
	reach X."""
	unit = 10.0 ** (math.floor(math.log10(x)) + 1 - digits)
	k = math.ceil(x / unit)
	out = float(f'{k * unit:.{digits}g}')
	return out if out >= x else float(f'{(k + 1) * unit:.{digits}g}')


def _smallest(counts, edges):
	"""{'min_q', 'min_p'} of bh_threshold, from the COUNTS of the bins of upper EDGES."""
	m, cumulative, lowest, rate = sum(counts), 0, None, 1.0
	for edge, c in zip(edges, counts):
		cumulative += c
		if c:
			lowest = edge if lowest is None else lowest
			rate = min(rate, edge * m / cumulative)
	rate = round_up(rate)
	return {'min_q': rate if rate < 1 else None, 'min_p': min(1.0, round_up(lowest))}


def fdr_histogram(img, geometry, scale, bins=FDR_BINS, log_min=FDR_LOG_MIN, grid=None, sample=None):
	"""ee.Dictionary {'p_value': [[bin start, count], ...]}: the histogram of log10 p of the pixels of IMG (the band
	p_value of trend_image) over GEOMETRY at SCALE metres, or on the pixels of GRID (a grid.Grid: those of a GeoTIFF,
	its crs and transform), each pixel counted once (unweighted). SAMPLE (a number of points): instead, those of the
	pixels of SCALE under that many random points of GEOMETRY (randomPoints and sampleRegions: each the p-value of one
	pixel, not averaged; the points without a value are left out), with the histogram in 'histogram'."""
	lp = img.select('p_value').max(10 ** log_min).min(1 - 1e-9).log10()
	if sample:
		points = ee.FeatureCollection.randomPoints(region=geometry, points=int(sample), seed=0, maxError=1)
		values = lp.rename('lp').sampleRegions(collection=points, scale=scale, geometries=False, tileScale=4)
		return values.filter(ee.Filter.notNull(['lp'])).reduceColumns(ee.Reducer.fixedHistogram(log_min, 0, bins),
		                                                              ['lp'])
	where = {'crs': grid.crs, 'crsTransform': [grid.res, 0, grid.xmin, 0, -grid.res, grid.ymax]} if grid else \
		{'scale': scale}
	return lp.reduceRegion(reducer=ee.Reducer.fixedHistogram(log_min, 0, bins).unweighted(), geometry=geometry,
	                       maxPixels=1e13, tileScale=4, **where)


def fdr_counts(histogram):
	"""The counts of each bin of the answer of fdr_histogram (its getInfo), [] without pixels."""
	rows = (histogram or {}).get('p_value') or (histogram or {}).get('histogram') or []
	return [row[1] for row in rows]


def fdr_threshold(img, geometry, scale, q, grid=None, sample=None):
	"""The threshold of Benjamini-Hochberg (bh_threshold) at the rate Q of the p-values of IMG (trend_image) over GEOMETRY
	(computed in Earth Engine: a histogram of the p-values at SCALE, on the pixels of GRID or on those under SAMPLE random
	points, see fdr_histogram), with 'scale' and, with SAMPLE, 'sampled'."""
	counts = fdr_counts(fdr_histogram(img, geometry, scale, grid=grid, sample=sample).getInfo())
	info = bh_threshold(counts, q) if counts else {'q': q, 'p_star': None, 'm': 0, 'significant': 0}
	info['scale'] = scale  # the pixels of the p-values (m)
	if sample:
		info['sampled'] = True  # m: the pixels under random points of the region
	return info


def fdr_mask(img, geometry, scale, q, grid=None, sample=None):
	"""IMG (trend_image) with only its pixels with p <= p* of Benjamini-Hochberg at the rate Q over GEOMETRY, and the
	threshold (fdr_threshold)."""
	info = fdr_threshold(img, geometry, scale, q, grid, sample)
	p_star = info['p_star'] or 0
	return img.updateMask(img.select('p_value').lte(p_star) if p_star else ee.Image.constant(0)), info


def nothing_significant(img, geometry, scale, alpha, grid=None, sample=None):
	"""Whether no pixel of IMG (trend_image, not masked) has p < ALPHA over GEOMETRY: {'alpha', 'm' (the pixels with a
	p-value), 'min_p', 'min_q' (as bh_threshold), 'scale' and, with SAMPLE, 'sampled'}, or None when some pixel has it or
	none has a p-value. From the histogram of fdr_mask, with the p-values below ALPHA in its first bin."""
	p = img.select('p_value')
	h = fdr_histogram(p.where(p.lt(alpha), 0).rename('p_value'), geometry, scale, grid=grid, sample=sample).getInfo()
	counts = [int(round(c or 0)) for c in fdr_counts(h)]
	if not sum(counts) or counts[0]:
		return None
	return {'alpha': alpha, 'm': sum(counts), **_smallest(counts, fdr_edges()), 'scale': scale,
	        **({'sampled': True} if sample else {})}


def nothing_text(info, what='trend'):
	"""The warning of a map without any significant pixel, from its INFO: that of fdr_mask (q) or of nothing_significant
	(alpha), with the smallest rate that keeps pixels; WHAT the map is of: 'trend' or 'difference'."""
	pixels = f"{info['m']} pixels with a p-value{' under random points of the region' if info.get('sampled') else ''}"
	rate, p = info.get('min_q'), info.get('min_p')
	keeps = (f'The smallest q that keeps pixels is {rate:.3g}, a map in which up to {100 * rate:.3g} % of the pixels kept '
	         'are expected to be false' if rate else 'No q below 1 keeps any pixel')
	if info.get('alpha') is not None:
		asked, keeps = f"p < {info['alpha']:g}", f'The smallest p-value is about {p:.3g}. {keeps[0].upper()}{keeps[1:]}'
	else:
		asked = f"FDR q = {info['q']:g}, Benjamini-Hochberg"
	empty = 'the map is empty' if info.get('alpha') is None or not info.get('sampled') else 'the map is empty, or nearly'
	return (f'No pixel has a significant {what} ({asked}), of {pixels}: {empty}. {keeps}. A threshold '
	        f'chosen to fill the map no longer controls its false pixels, and an empty map does not prove that there is no '
	        f'{what} (few years only show the strong ones).')


def _student_terms(df):
	"""The coefficients of the series in cos² θ of the two-sided Student's t of DF degrees of freedom (an integer >= 1,
	Abramowitz & Stegun 1972, 26.7.3 and 26.7.4): [1, 2/3, 2·4/(3·5), ...] (odd DF, up to cos^(DF-3)) or [1, 1/2,
	1·3/(2·4), ...] (even DF, up to cos^(DF-2))."""
	out, c = [1.0], 1.0
	for j in range(1, (df - 1) // 2 if df % 2 else df // 2):
		c *= (2 * j) / (2 * j + 1) if df % 2 else (2 * j - 1) / (2 * j)
		out.append(c)
	return out


def student_p(t, df):
	"""The two-sided p-value of T for Student's t with DF (an integer >= 1) degrees of freedom: 1 - A(|t| | DF), with
	A of Abramowitz & Stegun (1972), 26.7.3-4 (exact, a finite series in θ = atan(|t| / sqrt(DF)))."""
	th = math.atan(abs(t) / math.sqrt(df))
	c2, terms = math.cos(th) ** 2, _student_terms(df)
	series = sum(k * c2 ** j for j, k in enumerate(terms))
	if df % 2:
		a = 2 / math.pi * th if df == 1 else 2 / math.pi * (th + math.sin(th) * math.cos(th) * series)
	else:
		a = math.sin(th) * series
	return min(1.0, max(0.0, 1 - a))


def student_p_image(t, df, max_df):
	"""ee.Image of student_p of the image T with the degrees of freedom of the image DF (integers 2 to MAX_DF on each
	pixel; masked elsewhere): the same series, each where DF is that number."""
	th = t.abs().divide(df.sqrt()).atan()
	c2, sin, cos = th.cos().pow(2), th.sin(), th.cos()
	p = None  # unmasked to begin with: where() does not unmask the pixels of its image (those of the other DF)
	for d in range(2, int(max_df) + 1):
		series = ee.Image.constant(0)
		for k in reversed(_student_terms(d)):  # Horner
			series = series.multiply(c2).add(k)
		a = th.add(sin.multiply(cos).multiply(series)).multiply(2 / math.pi) if d % 2 else sin.multiply(series)
		pd = ee.Image.constant(1).subtract(a).max(0).min(1)
		p = ee.Image.constant(1).where(df.eq(d), pd) if p is None else p.where(df.eq(d), pd)
	if p is None:
		return t.multiply(0).updateMask(0).rename('p_value')
	return p.updateMask(t.mask()).updateMask(df.gte(2).And(df.lte(max_df))).rename('p_value')


def student_t(p, df):
	"""The |t| whose two-sided p-value (student_p) with DF degrees of freedom is P (bisection: student_p decreases)."""
	lo, hi = 0.0, 1.0
	while student_p(hi, df) > p and hi < 1e6:
		hi *= 2
	for _ in range(100):
		mid = (lo + hi) / 2
		lo, hi = (mid, hi) if student_p(mid, df) > p else (lo, mid)
	return hi


def z_threshold(p_star, n, k, lever=None):
	"""The |z| that a pixel needs to pass the threshold P_STAR of a map of standardized anomalies (services
	._z_comparison: t = z / sqrt(1/K + 1/N), N - 1 degrees of freedom) with N years of reference and K of the other
	period, all of them with a value on the pixel (with fewer, a pixel usually needs more): what the FDR asks in units of z,
	to read the map as the pixels where the change is surely large, not as the whole extent of the change. With LEVER,
	the map with the trend of the reference taken out (detrend): t = z / sqrt(1/K + 1/N + LEVER), N - 2 degrees of
	freedom, LEVER = (mean year of the other period - mean year of the reference)^2 / Sxx (detrend_lever). None
	without a threshold or with too few years of reference."""
	if not p_star or k < 1 or n < (DETREND_MIN_YEARS if lever is not None else 2):
		return None
	if lever is not None:
		return student_t(p_star, n - 2) * math.sqrt(1 / k + 1 / n + lever)
	return student_t(p_star, n - 1) * math.sqrt(1 / k + 1 / n)


DETREND_MIN_YEARS = 4  # the years of reference of a pixel of a z map without its trend: 2 degrees of freedom


def detrend_lever(ref_years, other_years):
	"""(mean of OTHER_YEARS - mean of REF_YEARS)^2 / Sxx, Sxx = sum of (year - mean)^2 over REF_YEARS: how far the
	trend of the reference is carried to the other period, in the variance of its prediction (Draper & Smith
	1998)."""
	m = sum(ref_years) / len(ref_years)
	sxx = sum((y - m) ** 2 for y in ref_years)
	return (sum(other_years) / len(other_years) - m) ** 2 / sxx


def detrended_z(ref, other, t0, max_df):
	"""Image of the bands z, difference, reference, reference_std, other and p_value (services.Z_BANDS) of a map of
	standardized anomalies with the linear trend of the reference taken out, from the collections REF and OTHER of
	yearly_collection (bands 't', the year, and 'value'). On each pixel, the least-squares line of the values of the
	reference years (y = a + b t, n years with a value), its residual standard deviation s = sqrt(SSE / (n - 2)) and
	its prediction at the mean year of the other period (t_o, of its k years with a value): reference = that
	prediction, difference = the mean of the other period - reference, z = difference / s, and the two-sided p-value
	of Student's t of a prediction of the mean of k new values (Draper & Smith 1998): t = difference / (s sqrt(1/k
	+ 1/n + (t_o - mean year)^2 / Sxx)), n - 2 degrees of freedom (the mean of k predictions is the prediction at their
	mean year; the years taken as independent). Every band masked where the pixel has fewer than DETREND_MIN_YEARS
	years, and z and p_value also where the line goes through every value (s 0 but for rounding). T0 (a year) centres the years, for the precision of the sums; MAX_DF the largest n - 2."""
	def terms(img):
		t = img.select('t').toDouble().subtract(t0)
		y = img.select('value').toDouble()
		return (ee.Image.cat([t.multiply(0).add(1), t, y, t.multiply(t), t.multiply(y), y.multiply(y)])
		        .rename(['n', 'st', 'sy', 'stt', 'sty', 'syy']).updateMask(y.mask()))
	s = ee.ImageCollection(ref.map(terms)).sum()
	n = s.select('n')
	tbar, ybar = s.select('st').divide(n), s.select('sy').divide(n)
	sxx = s.select('stt').subtract(s.select('st').multiply(tbar))
	sxy = s.select('sty').subtract(s.select('st').multiply(ybar))
	syy = s.select('syy').subtract(s.select('sy').multiply(ybar))
	slope = sxy.divide(sxx)
	sse = syy.subtract(slope.multiply(sxy))
	# a line through every value: what is left of SSE is rounding (of the order of 1e-16 of the sum of the squares)
	exact = sse.lte(s.select('syy').multiply(1e-10))
	sd = sse.max(0).divide(n.subtract(2)).sqrt()
	sd = sd.updateMask(exact.Not().And(n.gte(DETREND_MIN_YEARS)))
	oth = ee.ImageCollection(other.map(lambda img: ee.Image.cat([
		img.select('t').toDouble().subtract(t0), img.select('value').toDouble()]).rename(['t', 'value'])
		.updateMask(img.select('value').mask())))
	k = oth.select('value').count().toDouble()
	mean = oth.mean()
	t_o, b = mean.select('t'), mean.select('value')
	pred = ybar.add(slope.multiply(t_o.subtract(tbar)))
	diff = b.subtract(pred)
	se = sd.multiply(k.pow(-1).add(n.pow(-1)).add(t_o.subtract(tbar).pow(2).divide(sxx)).sqrt())
	p = student_p_image(diff.divide(se), n.subtract(2).round(), max_df)
	return ee.Image.cat([diff.divide(sd), diff, pred, sd, b, p]).updateMask(n.gte(DETREND_MIN_YEARS))


def fdr_note(info):
	"""The FDR of a map in words, e.g. 'FDR q = 0.1 (Benjamini-Hochberg): p <= 0.0031, 1520 of 48210 pixels' and, in
	a map of z, the |z| it asks ('|z| >= 4.3 with 20 and 1 years')."""
	head = f"FDR q = {info['q']:g} (Benjamini-Hochberg)"
	if not info.get('m'):
		return f'{head}: no pixel with a p-value'
	if not info.get('p_star'):
		return f"{head}: no significant pixel of {info['m']}"
	return f"{head}: p <= {info['p_star']:.3g}, {info['significant']} of {info['m']} pixels" + (
		f" of {info['scale']:g} m" if info.get('scale') else '') + (' (random points)' if info.get('sampled') else '') + (
		f"; |z| >= {math.ceil(info['z_star'] * 10) / 10:g} with {info['years'][0]} and {info['years'][1]} years"
		if info.get('z_star') else '')


def is_temperature(index=None, unit=None):
	"""Whether the variable INDEX of the catalog, or the data of Earth Engine by their ID (INDEX None) with the UNIT
	given, are a temperature."""
	if index:
		return str(index).upper() in TEMPERATURES
	return str(unit or '').strip().strip('[]').lower() in TEMPERATURE_UNITS


def diverging(index=None, unit=None):
	"""The colours of a change (a slope, a tau, a z or a difference) of the variable INDEX, or of data with UNIT (see
	is_temperature): from blue (cooler) to red (warmer) for a temperature, from purple (less) to orange (more) for the
	aerosols, the albedo and the clouds, from blue (less) to brown (more) for the chlorophyll of the water, from red (less) to green
	(more) for the others."""
	if str(index or '').upper() in NEUTRAL:
		return DIVERGING_NEUTRAL
	if str(index or '').upper() in CHLOROPHYLL:
		return DIVERGING_CHLOROPHYLL
	return DIVERGING_TEMPERATURE if is_temperature(index, unit) else DIVERGING


def signs(ramp):
	"""The colours (below 0, above 0) of the bars of the anomalies of a variable whose changes have the colours RAMP
	(diverging): SIGNS, or those near the ends of the other ramps."""
	return SIGNS if ramp is DIVERGING else (ramp[1], ramp[-2])


def vis(output, lo=None, hi=None, palette=DIVERGING):
	"""Colour ramp of an output of the trends (or of a difference, output='difference') from the range of its
	values LO-HI: symmetric around 0 for slope, z and differences, with the colours PALETTE (see diverging)."""
	if output == 'tau':
		return {'min': -1.0, 'max': 1.0, 'palette': palette}
	if output == 'p_value':
		return {'min': 0.0, 'max': 0.1, 'palette': P_VALUE}
	if output in ('slope', 'z', 'difference'):
		m = max(abs(lo or 0), abs(hi or 0)) or (1.96 if output == 'z' else 1e-6)
		return {'min': -m, 'max': m, 'palette': palette}
	if output == 'n':
		return {'min': lo if lo is not None else 0, 'max': hi if hi is not None else 10, 'palette': YEARS}
	return None  # intercept: the colours of the variable


# Trends of a series -------------------------------------------------------------------------------------------------

def mann_kendall(years, values):
	"""(n, tau, z, p_value) of VALUES against YEARS (lists of the same length, None values left out)."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	n = len(pts)
	if n < 2:
		return n, None, None, None
	s = sum((pts[j][1] > pts[i][1]) - (pts[j][1] < pts[i][1]) for i in range(n) for j in range(i + 1, n))
	tau = s / (n * (n - 1) / 2)
	z = mk_z(s, n)
	return n, tau, z, math.erfc(abs(z) / math.sqrt(2))


def mk_z(s, n):
	"""Mann-Kendall Z of S (the number of pairs that rise minus those that fall) of N values, with the continuity
	correction: (S - sign(S)) / sqrt(n (n - 1) (2 n + 5) / 18), 0 when S = 0."""
	return 0.0 if s == 0 else (s - math.copysign(1, s)) / math.sqrt(n * (n - 1) * (2 * n + 5) / 18)


def lag_r(series, k):
	"""Autocorrelation of lag K (years) of SERIES ({year: value}): sum (a(t) - m) (a(t + k) - m) over the years t
	and t + k with data / sum (a(t) - m)^2 (m: the mean); 0 if the values are all equal."""
	m = sum(series.values()) / len(series)
	den = sum((a - m) ** 2 for a in series.values())
	num = sum((a - m) * (series[t + k] - m) for t, a in series.items() if t + k in series)
	return num / den if den else 0.0


def _tied(a, b):
	return abs(a - b) <= TIE * (abs(a) + abs(b))


def _ranks(values):
	"""Ranks of VALUES (1 ... n; ties, values that differ by less than TIE: their mean rank)."""
	return [1 + sum(0.5 if _tied(o, v) else float(o < v) for j, o in enumerate(values) if j != i)
	        for i, v in enumerate(values)]


def hamed_rao_ratio(years, values, slope):
	"""n/n* of Hamed & Rao (1998) of VALUES against YEARS, with Sen's SLOPE (see the docstring of the module); 1
	with fewer than 3 years or an estimate <= 0."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	n = len(pts)
	if n < 3:
		return 1.0
	ranks = dict(zip([x for x, _ in pts], _ranks([y - slope * (x - pts[0][0]) for x, y in pts])))
	total = 0.0
	for k in range(1, min(n - 3, pts[-1][0] - pts[0][0]) + 1):
		r = lag_r(ranks, k)
		if abs(r) > Z_LAG / math.sqrt(n):
			total += (n - k) * (n - k - 1) * (n - k - 2) * r
	ratio = 1 + 2 * total / (n * (n - 1) * (n - 2))
	return ratio if ratio > 0 else 1.0


def ar1_phi(years, values, slope):
	"""The phi of the test mk-ar1 of VALUES against YEARS, with Sen's SLOPE (see the docstring of the module): the lag-1
	autocorrelation of the values without their trend, corrected for its bias and not cut to 0-AR1_MAX; None with fewer
	than AR1_YEARS years. Values all on their line, whose differences are of rounding, have r = 0."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	n = len(pts)
	if n < AR1_YEARS:
		return None
	d = {x: y - slope * (x - pts[0][0]) for x, y in pts}
	m = sum(d.values()) / n
	den = sum((v - m) ** 2 for v in d.values())
	pairs = sum(x + 1 in d for x in d)
	flat = den <= n * (TIE * max(abs(y) for _, y in pts)) ** 2
	r = 0.0 if flat or not pairs else lag_r(d, 1) * (n - 1) / pairs
	return (n * r + 2) / (n - 4)


def ar1_ratio(n, phi):
	"""n/n* of Hamed & Rao (1998) of N years of a Gaussian AR(1) of parameter PHI (see the docstring of the module)."""
	total = sum((n - k) * (n - k - 1) * (n - k - 2) * math.asin(phi ** k / 2) for k in range(1, n - 2))
	return 1 + 12 / math.pi * total / (n * (n - 1) * (n - 2))


def ar1_test(years, values, slope=None):
	"""{z, p_value, n_ratio, phi} of the test mk-ar1 of VALUES against YEARS, with Sen's SLOPE (computed if None); all
	None with fewer than AR1_YEARS years."""
	n, _, z, _ = mann_kendall(years, values)
	if n < AR1_YEARS:
		return {'z': None, 'p_value': None, 'n_ratio': None, 'phi': None}
	phi = min(max(ar1_phi(years, values, sen(years, values)[0] if slope is None else slope), 0.0), AR1_MAX)
	ratio = ar1_ratio(n, phi)
	z /= math.sqrt(ratio)
	return {'z': z, 'p_value': math.erfc(abs(z) / math.sqrt(2)), 'n_ratio': ratio, 'phi': phi}


def tfpw_series(years, values, slope):
	"""(years, blended values, r1) of the trend-free pre-whitening of Yue et al. (2002) of VALUES against YEARS,
	with Sen's SLOPE (see the docstring of the module)."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	x0 = pts[0][0] if pts else 0  # the years from the first: the same blended trend, without rounding
	detrended = {x: y - slope * (x - x0) for x, y in pts}
	r1 = lag_r(detrended, 1) if len(detrended) > 1 else 0.0
	out = [(x, d - r1 * detrended[x - 1] + slope * (x - x0)) for x, d in detrended.items() if x - 1 in detrended]
	return [x for x, _ in out], [y for _, y in out], r1


def trend_test(years, values, test='mk'):
	"""{n, tau, z, p_value, n_ratio, r1} of VALUES against YEARS with the trend test TEST (TESTS; see the
	docstring of the module): n is the years with data; n_ratio (hamed-rao and mk-ar1) and r1 (tfpw) None for the other tests;
	tau, z and p_value None if the test needs more years."""
	test = check_test(test)
	n, tau, z, p = mann_kendall(years, values)
	out = {'n': n, 'tau': tau, 'z': z, 'p_value': p, 'n_ratio': None, 'r1': None}
	if test == 'mk' or tau is None:
		return out
	if n < 3:
		return dict(out, tau=None, z=None, p_value=None)
	slope, _ = sen(years, values)
	if test == 'mk-ar1':
		a = ar1_test(years, values, slope)
		return dict(out, tau=None if a['z'] is None else tau, z=a['z'], p_value=a['p_value'], n_ratio=a['n_ratio'])
	if test == 'hamed-rao':
		ratio = hamed_rao_ratio(years, values, slope)
		z = z / math.sqrt(ratio)
		return dict(out, z=z, p_value=math.erfc(abs(z) / math.sqrt(2)), n_ratio=ratio)
	by, bv, r1 = tfpw_series(years, values, slope)
	nb, tau, z, p = mann_kendall(by, bv)
	return dict(out, tau=tau, z=z, p_value=p, r1=r1)


def _median(xs):
	xs = sorted(xs)
	m = len(xs) // 2
	return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def sen(years, values, first=None):
	"""(slope, intercept) of the Sen line of VALUES against YEARS; the intercept is its value in FIRST (default: the
	first year with a value)."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	if len(pts) < 2:
		return None, None
	slope = _median([(pts[j][1] - pts[i][1]) / (pts[j][0] - pts[i][0])
	                 for i in range(len(pts)) for j in range(i + 1, len(pts)) if pts[j][0] != pts[i][0]])
	first = pts[0][0] if first is None else first
	return slope, _median([y - slope * (x - first) for x, y in pts])


def deseasonalized_years(monthly, min_months=None):
	"""The yearly values of each region from its MONTHLY values ([{region, part (1-12), year, value, n_pixels,
	n_images}], those of trend_table with step 'monthly'), each month weighing the same: the mean of the monthly means
	of the years (the climatology) plus the mean of the anomalies of the months of that year with a value (each month
	against its own mean over the years). So the months with more clear images (summer, for the LST) do not weigh
	more, and a missing month does not move the year by its usual value. A year needs MIN_MONTHS months with a value
	(default: half of the months that have values in any year, rounded up). [{region, part 0, year, value, n_months,
	n_pixels (min of its months), n_images (sum)}]."""
	out = []
	by_region = {}
	for r in monthly:
		if r.get('value') is not None and math.isfinite(float(r['value'])):
			by_region.setdefault(r['region'], []).append(r)
	for region, rows in sorted(by_region.items()):
		months = {}
		for r in rows:
			months.setdefault(r['part'], []).append(float(r['value']))
		clim = {m: sum(v) / len(v) for m, v in months.items()}
		base = sum(clim.values()) / len(clim)
		need = min_months if min_months is not None else math.ceil(len(clim) / 2)
		years = {}
		for r in rows:
			years.setdefault(r['year'], []).append(r)
		for y, part in sorted(years.items()):
			if len(part) < need:
				continue
			anomaly = sum(float(r['value']) - clim[r['part']] for r in part) / len(part)
			pix = [r.get('n_pixels') for r in part if r.get('n_pixels') is not None]
			imgs = [r.get('n_images') for r in part if r.get('n_images') is not None]
			out.append({'region': region, 'part': 0, 'year': y, 'value': base + anomaly, 'n_months': len(part),
			            'n_pixels': min(pix) if pix else None, 'n_images': sum(imgs) if imgs else None})
	return out


def trend_rows(yearly, step, first=None, min_years=MIN_YEARS, alpha=0.05, test='mk', change=True):
	"""Trend of each region and part of YEARLY ([{region, part, year, value}]) with the trend test TEST (TESTS):
	[{region, part, key, label, n, tau, z, p_value, significant, slope, intercept, first_year, last_year, n_ratio,
	r1, p_ar1, phi}], significant if p_value < ALPHA; n_ratio (n/n*, hamed-rao and mk-ar1) and r1 (tfpw) None for the other
	tests; p_ar1 and phi, whatever TEST, the p-value and the phi of the test mk-ar1 (None with fewer than AR1_YEARS years). With
	CHANGE, also CHANGE_COLUMNS: whether the slope changes within the period (None with fewer than CHANGE_YEARS years)."""
	test = check_test(test)
	groups = {}
	for r in yearly:
		groups.setdefault((r['region'], r['part']), []).append(r)
	out = []
	for (region, part), rows in sorted(groups.items()):
		years = [r['year'] for r in rows]
		values = [r['value'] for r in rows]
		t = trend_test(years, values, test)
		n, tau, z, p = t['n'], t['tau'], t['z'], t['p_value']
		ok = n >= min_years and tau is not None
		# Sen's line with the years of the map (a correction that needs more years leaves only the test without values)
		slope, intercept = sen(years, values, first) if n >= max(min_years, 2) else (None, None)
		ar1 = ar1_test(years, values) if n >= max(min_years, 2) else {'p_value': None, 'phi': None}
		valid = [x for x, y in zip(years, values) if y is not None]
		out.append({'region': region, 'part': part, 'key': part_key(step, part), 'label': part_label(step, part),
		            'n': n, 'tau': tau if ok else None, 'z': z if ok else None, 'p_value': p if ok else None,
		            'significant': bool(ok and p < alpha), 'slope': slope, 'intercept': intercept,
		            'first_year': min(valid) if valid else None, 'last_year': max(valid) if valid else None,
		            'n_ratio': t['n_ratio'] if ok else None, 'r1': t['r1'] if ok else None,
		            'p_ar1': ar1['p_value'], 'phi': ar1['phi'],
		            **(change_columns(years, values, alpha) if change else {})})
	return out


def _hinges(ts, ys, phi, step=False):
	"""[(T, rss, i, residuals)] of the line in two parts of YS against TS (years from the first) that meet in ts[i], for every i
	with CHANGE_SIDE years or more on each side, by generalized least squares with the AR(1) errors of PHI (ordinary with 0). STEP: of
	a line with one slope and a jump after ts[i] instead, with STEP_SIDE years or more on each side."""
	n = len(ts)

	def white(v):  # independent errors: each value minus phi^gap times the one before (years may be missing)
		out = [v[0]]
		for j in range(1, n):
			r = phi ** (ts[j] - ts[j - 1])
			out.append((v[j] - r * v[j - 1]) / math.sqrt(1 - r * r))
		return out

	def dot(a, b):
		return sum(x * y for x, y in zip(a, b))

	def minus(v, base):  # V without its projection on each (orthogonal) vector of BASE
		for b in base:
			k = dot(v, b) / dot(b, b)
			v = [x - k * y for x, y in zip(v, b)]
		return v
	one = white([1.0] * n)
	base = [one, minus(white([float(t) for t in ts]), [one])]
	y = minus(white(ys), base)
	out, total = [], dot(y, y)
	side = STEP_SIDE if step else CHANGE_SIDE
	for i in range(side - 1, n - side):
		h = minus(white([float(t > ts[i]) if step else max(float(t - ts[i]), 0.0) for t in ts]), base)
		hh, hy = dot(h, h), dot(h, y)
		rss = max(total - hy * hy / hh, 0.0)
		t = math.copysign(math.inf, hy) if rss == 0 else hy / math.sqrt(hh * rss / (n - 3))
		out.append((t, rss, i, [a - hy / hh * b for a, b in zip(y, h)]))
	return out


def change_p(t, n):
	"""The p-value of T, the largest |T(c)| of slope_change, with N years: from CHANGE_T, log-linear between its values, and
	never below the last of CHANGE_P."""
	t, sizes = abs(t), sorted(CHANGE_T)
	n = min(max(n, sizes[0]), sizes[-1])
	b = next(k for k in sizes if k >= n)
	a = max((k for k in sizes if k <= n))
	w = 0.0 if a == b else (1 / a - 1 / n) / (1 / a - 1 / b)
	cuts = [x + w * (y - x) for x, y in zip(CHANGE_T[a], CHANGE_T[b])]
	if t >= cuts[-1]:
		return CHANGE_P[-1]
	if t <= cuts[0]:
		return 1 - (1 - CHANGE_P[0]) * t / cuts[0]
	i = next(j for j in range(1, len(cuts)) if t < cuts[j])
	low, high = math.log(CHANGE_P[i - 1]), math.log(CHANGE_P[i])
	return math.exp(low + (high - low) * (t - cuts[i - 1]) / (cuts[i] - cuts[i - 1]))


def slope_change(years, values):
	"""{year, p_value, phi, t, step} of the test of a change of the slope of VALUES against YEARS in an unknown year (see the docstring of
	the module): year, the last one of the first part, the most likely change; step, the first year after
	an abrupt step that fits at least as well as the change of slope, or None; None with fewer than CHANGE_YEARS years with data."""
	pts = sorted((x, float(y)) for x, y in zip(years, values) if y is not None)
	n = len(pts)
	if n < CHANGE_YEARS:
		return None
	ts, mean = [x - pts[0][0] for x, _ in pts], sum(y for _, y in pts) / n
	ys = [y - mean for _, y in pts]
	tiny = n * (TIE * max(abs(y) for _, y in pts)) ** 2  # differences of rounding
	slope = sum((t - sum(ts) / n) * y for t, y in zip(ts, ys)) / sum((t - sum(ts) / n) ** 2 for t in ts)
	line = [y - slope * (t - sum(ts) / n) for t, y in zip(ts, ys)]
	if sum(e * e for e in line) <= tiny:  # all on one line
		return {'year': None, 'p_value': 1.0, 'phi': 0.0, 't': 0.0, 'step': None}
	_, rss, i, e = min(_hinges(ts, ys, 0.0), key=lambda h: h[1])
	if rss <= tiny:  # all on a line in two parts
		return {'year': pts[i][0], 'p_value': CHANGE_P[-1], 'phi': 0.0, 't': math.inf, 'step': None}
	at = dict(zip(ts, e))
	pairs = [at[t] * at[t + 1] for t in ts if t + 1 in at]
	r = sum(pairs) / len(pairs) * (n - 1) / rss if pairs else 0.0
	phi = min(max((n * r + 4) / (n - 8), 0.0), CHANGE_MAX)
	t, rss, i, _ = max(_hinges(ts, ys, phi), key=lambda h: abs(h[0]))
	_, other, k, _ = min(_hinges(ts, ys, phi, step=True), key=lambda h: h[1])
	return {'year': pts[i][0], 'p_value': change_p(t, n), 'phi': phi, 't': t, 'step': pts[k + 1][0] if other <= rss else None}


CHANGE_COLUMNS = ('p_change', 'change_year', 'slope_until', 'p_until', 'value_until', 'slope_since', 'p_since', 'value_since',
                  'step_year')


def change_parts(years, values, year):
	"""[(years, values)] with data up to YEAR (change_year) and after it."""
	pts = sorted((x, y) for x, y in zip(years, values) if y is not None)
	return [tuple(map(list, zip(*part))) for part in ([p for p in pts if p[0] <= year], [p for p in pts if p[0] > year])]


def change_columns(years, values, alpha=0.05):
	"""The CHANGE_COLUMNS of a row of trend_rows: p_change (slope_change) and, if it is below ALPHA, the year and the trend of each
	part, with the value of its Sen line in that year (value_until, value_since, for the charts), and step_year, the
	first year after an abrupt step that fits at least as well; the others, None."""
	out = dict.fromkeys(CHANGE_COLUMNS)
	found = slope_change(years, values)
	if found is None:
		return out
	out['p_change'] = found['p_value']
	if found['p_value'] >= alpha or found['year'] is None:
		return out
	out['change_year'], out['step_year'] = found['year'], found['step']
	for name, (x, y) in zip(('until', 'since'), change_parts(years, values, found['year'])):
		n, _, z, _ = mann_kendall(x, y)
		out[f'slope_{name}'], out[f'value_{name}'] = sen(x, y, found['year'])
		out[f'p_{name}'] = math.erfc(abs(z) / math.sqrt(ar1_ratio(n, found['phi'])) / math.sqrt(2))
	return out


def change_lines(row):
	"""[(first year, last year, slope, value in the year of the change, p-value)] of the Sen line of each part of the trend ROW
	(trend_rows) that changes, for the charts; [] without a change."""
	if row.get('change_year') is None:
		return []
	return [(row['first_year'], row['change_year'], row['slope_until'], row['value_until'], row['p_until']),
	        (row['change_year'], row['last_year'], row['slope_since'], row['value_since'], row['p_since'])]


def _signed(v, es=False):
	"""V with its sign and 2 significant figures, without exponent: +0.0066, -0.000032, +1200."""
	if not v:
		return '0'
	rounded = float(f'{v:.1e}')
	text = f'{rounded:+.{max(0, 1 - math.floor(math.log10(abs(rounded))))}f}'
	return text.replace('.', ',') if es else text


def change_text(row, unit=None, season=None, alpha=0.05, lang='en'):
	"""What the change of the trend ROW (trend_rows) says, in words, in LANG ('en' or 'es'), or None without a change: «it rose
	until about 2000 (+0.0066 per year) and has no significant trend since (+0.000032 per year)»."""
	if row.get('change_year') is None:
		return None
	es = lang == 'es'
	year = composite.year_name(int(row['change_year']), season)
	a, b = row['slope_until'], row['slope_since']
	first, then = row['p_until'] < alpha and a != 0, row['p_since'] < alpha and b != 0
	unit = (unit or '').strip('[]').replace('unitless', '')  # as services gives it: '[%]', '[unitless]'
	per = f"{f' {unit}' if unit else ''} {'por año' if es else 'per year'}"
	a_text, b_text = (f'({_signed(v, es)}{per})' for v in (a, b))
	step = ''
	if row.get('step_year') is not None:
		when = composite.year_name(int(row['step_year']), season)
		step = f', pero un escalón brusco en {when} encaja al menos igual de bien' if es else f', but an abrupt step in {when} fits at least as well'
	if not first and not then:
		return (f'su pendiente cambia hacia {year}, aunque ninguna de las dos partes tiene una tendencia significativa ({_signed(a, es)}{per} hasta '
		        f'entonces, {_signed(b, es)}{per} desde entonces)' if es else
		        f'its slope changes about {year}, though neither part has a significant trend ({_signed(a)}{per} until then, {_signed(b)}{per} since)') + step
	how = ''
	if first and then and a * b > 0 and abs(a) != abs(b):
		how = ((' más deprisa' if es else ' faster') if abs(b) > abs(a) else (' más despacio' if es else ' more slowly'))
	if es:
		start = (('subió' if a > 0 else 'bajó') if first else 'no tiene tendencia significativa') + f' hasta alrededor de {year} {a_text}'
		end = (('sube' if b > 0 else 'baja') + how if then else 'no tiene tendencia significativa') + f' desde entonces {b_text}'
		return f'{start} y {end}{step}'
	start = ('it ' + ('rose' if a > 0 else 'fell') if first else 'it has no significant trend') + f' until about {year} {a_text}'
	end = (('rises' if b > 0 else 'falls') + how if then else 'has no significant trend') + f' since {b_text}'
	return f'{start} and {end}{step}'


def change_warning(rows, alpha=0.05, unit=None, season=None):
	"""The warning of the trends ROWS (trend_rows) whose slope changes within the period (p_change < ALPHA), or None."""
	found = [r for r in rows if r.get('change_year') is not None]
	if not found:
		return None
	several = len({r['region'] for r in rows}) > 1
	names = [' '.join(([str(r['region'])] if several else []) + ([r['label']] if r['part'] else [])) for r in found]
	said = [f"{f'{name}: ' if name else ''}{change_text(r, unit, season, alpha)}" for name, r in zip(names, found)][:3]
	tested = sum(r.get('p_change') is not None for r in rows)
	return (f"the trend changes within the period (p_change < {alpha:g}): {'; '.join(said)}"
	        + (f'; and {len(found) - 3} more' if len(found) > 3 else '')
	        + '. The slope of the whole period does not say what happens now. The year is approximate, and no significant trend '
	        'is not proof that nothing changes'
	        + (f'. About {max(1, round(tested * alpha))} of the {tested} trends tested may seem to change by chance' if tested * alpha >= 0.5 else ''))


METRIC_COLUMNS = ('other_metric', 'slope_other', 'p_other')  # of a row whose trend was also computed with the other metric
OTHER_METRIC = {'mean': 'median', 'median': 'mean', 'p50': 'mean'}  # the two usual summaries of the images of a year


def other_metric(metric):
	"""The metric with which the trend of the yearly METRIC is compared (OTHER_METRIC), or None: a maximum or a total has none."""
	return OTHER_METRIC.get(str(metric).strip().lower())


def metric_columns(rows, others, metric):
	"""The trends ROWS (trend_rows) with METRIC_COLUMNS: the METRIC of OTHERS, the trends of the same regions and parts with it,
	and their slope and p-value."""
	by = {(r['region'], r['part']): r for r in others}
	return [dict(r, other_metric=metric, slope_other=o.get('slope'), p_other=o.get('p_value'))
	        for r in rows for o in [by.get((r['region'], r['part']), {})]]


def metric_differs(row, alpha=0.05):
	"""Whether the trend ROW depends on the metric of each year (METRIC_COLUMNS), at ALPHA: 'sign' (the slopes have opposite signs and
	one of them at least is significant), 'significance' (only one is significant, without a change of sign) or None."""
	p, other = row.get('p_value'), row.get('p_other')
	if p is None or other is None or row.get('slope') is None or row.get('slope_other') is None:
		return None
	yes = (p < alpha) + (other < alpha)
	if yes and row['slope'] * row['slope_other'] < 0:
		return 'sign'
	return 'significance' if yes == 1 else None


def p_near(p, alpha=0.05):
	"""P in words, with the digits that tell it from ALPHA: p = 0.032, p < 0.001, and p = 0.0496, not 0.05."""
	if p < 0.001 <= alpha:
		return 'p < 0.001'
	for digits in range(2, 8):
		text = f'{p:.{digits}g}'
		if p == alpha or (float(text) != alpha and (float(text) < alpha) == (p < alpha)):
			break
	return f'p = {text}'


def metric_warning(rows, metric, alpha=0.05, unit=None):
	"""The warning of the trends ROWS (trend_rows with metric_columns) of the yearly METRIC that depend on it (metric_differs), or
	None. A change of sign and a mere crossing of ALPHA are not the same: in simulations (10 and 30 years, 4 and 15 images a year, some
	with low outliers), with the same trend in both metrics, only one of them was significant in up to a quarter of the series, above all
	with trends that the test barely sees, and the slopes of the significant ones had opposite signs in 0.2 % or less."""
	unit = (unit or '').strip('[]').replace('unitless', '')
	per = f"{f' {unit}' if unit else ''} per year"
	several = len({r['region'] for r in rows}) > 1
	mine = 'median' if other_metric(metric) == 'mean' else 'mean'
	out = []

	def said(found):
		each = []
		for r in found[:3]:
			name = ' '.join(([str(r['region'])] if several else []) + ([r['label']] if r['part'] else []))
			each.append(f"{f'{name}: ' if name else ''}{mine} {_signed(r['slope'])}{per} ({p_near(r['p_value'], alpha)}), "
			            f"{r['other_metric']} {_signed(r['slope_other'])}{per} ({p_near(r['p_other'], alpha)})")
		return '; '.join(each) + (f'; and {len(found) - 3} more' if len(found) > 3 else '')
	of = f' (in %d of {len(rows)} trends)' if len(rows) > 1 else ''
	sign = [r for r in rows if metric_differs(r, alpha) == 'sign']
	if sign:
		out.append(f'the sign of the slope depends on how the images of each year are summarized{of and of % len(sign)}: {said(sign)}. A slope '
		           f'with p >= {alpha:g} is not a trend the other way, but the significant one rests on that choice: some images of each year '
		           '(clouds, haze, the tide, a flood) or their dates may make it. Do not take it as a change of the region before looking at '
		           'the values of each year and each day')
	near = [r for r in rows if metric_differs(r, alpha) == 'significance']
	if near:
		out.append(f'the trend is significant (p < {alpha:g}) with only one of the two summaries of the images of each year, without a change of '
		           f'sign{of and of % len(near)}: {said(near)}. This is weak evidence, not a contradiction: two summaries of the same trend often '
		           'differ so by chance, above all if it is weak (up to a quarter of the series of our simulations). Give both, and do not '
		           'choose the metric by its p-value')
	return '. '.join([out[0], out[1][0].upper() + out[1][1:]] if len(out) > 1 else out) or None


def ar1_warning(rows, alpha=0.05, test='mk'):
	"""The warning of the trends ROWS (trend_rows) significant with TEST at ALPHA that are not with mk-ar1, and of those
	significant with both whose phi is above AR1_HIGH; or None."""
	test, out = check_test(test), []
	several = len({r['region'] for r in rows}) > 1

	def names(found):
		each = [' '.join(([str(r['region'])] if several else []) + ([r['label']] if r['part'] else [])) for r in found]
		return f' ({_list(each)})' if any(each) else ''
	yes = [r for r in rows if r['significant'] and r['p_ar1'] is not None]
	lost = [r for r in yes if r['p_ar1'] >= alpha]
	if lost:
		every = sum(r['significant'] for r in rows)
		out.append((f'the only significant trend{names(lost)} ' if every == 1 else f'{len(lost)} of the {every} significant trends{names(lost)} ') +
		           f"{'is' if len(lost) == 1 else 'are'} not significant with MK-AR1 (p_ar1 >= {alpha:g}), which takes into account that each "
		           f'year depends on the one before: {TEST_SHORT[test]} may see a trend in a few good or bad years in a row. An abrupt change '
		           '(a fire, a felling) looks the same to MK-AR1: see the yearly values before ruling it out')
	high = [r for r in yes if r['p_ar1'] < alpha and r['phi'] > AR1_HIGH]
	if high:
		out.append(f"the years of {len(high)} significant trend{'' if len(high) == 1 else 's'}{names(high)} depend much on the one before "
		           f'(phi above {AR1_HIGH:g}, estimated from few years): if it is really so, MK-AR1 finds false trends too often too (in simulations of 26 '
		           'years, 9 % with phi 0.6 and 12 % with 0.8, instead of 5 %)')
	return '; '.join(out) or None


def test_warning(test):
	"""The warning of the tests hamed-rao and tfpw, which do not mend Mann-Kendall with few years; None for the others."""
	test = check_test(test)
	if test not in ('hamed-rao', 'tfpw'):
		return None
	return (f'{TEST_SHORT[test]} finds more false trends than Mann-Kendall in series as short as those of the satellites: in simulations of 26 '
	        f'years that depend on the one before (phi 0.3), {LIBERAL[test]} % instead of 5 % (Mann-Kendall {LIBERAL["mk"]} %, MK-AR1 '
	        f'{LIBERAL["mk-ar1"]} %). Better test mk-ar1')


# Seasonal and regional Kendall tests -------------------------------------------------------------------------------

COMBINED_MIN = 2  # series (parts of the year or regions) with a trend to combine
HOMOGENEITY_PIVOT = 1e-6  # series (nearly) identical in their order: no inverse
HOMOGENEITY_YEARS = 3  # years per series that the corrected homogeneity test needs to estimate their correlations: in simulations
# with 2 (12 series of 24 years, half of them with a trend of 2 standard deviations) it found the difference in 32 % of
# the cases if the series are independent and 53 % with a correlation of 0.6, the published test in 87 and 70 %; with 3,
# in 87 and 100 % (96 and 98 %), and in one series alone in 70 % with 0.6 (11 %)
COMBINED_YEARS = 10  # years: with fewer, the covariances of the series, and so p_corrected, are noisy
HOMOGENEITY_PHI = 0.2  # mean phi of the series from which regions_note says that the homogeneity test finds too many
# differences: in simulations of 2 equal trends with a correlation of 0.6 over 26 and 42 years (600 to 1500 each), 4 and 5 % with
# phi 0, 7 and 10 % with 0.2, 10 and 14 % with 0.3 and 27 and 24 % with 0.6. With the same slope (0.05 standard deviations a year)
# and noise 3 times higher in one of them, 23 and 68 % with phi 0: it compares the Z


def _sgn(a, b):
	return 0 if a is None or b is None or _tied(a, b) else (1 if a > b else -1)


def _kendall_var(values):
	"""The variance of S of Mann-Kendall of VALUES (without None), corrected for the ties (TIE):
	(n (n - 1) (2 n + 5) - sum of t (t - 1) (2 t + 5)) / 18, t the sizes of the groups of tied values."""
	n = len(values)
	groups, left = [], sorted(values)
	while left:
		g = [v for v in left if _tied(v, left[0])]
		groups.append(len(g))
		left = left[len(g):]
	return (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in groups)) / 18


def kendall_covariance(a, b, years):
	"""The covariance of the S of Mann-Kendall of two series A and B ({year: value}) over YEARS (all the years of
	both), the estimator of Dietz & Killeen (1981) as Hirsch & Slack (1984) use it with missing values: (K + 4 sum_j
	R_j^A R_j^B - n (n_A + 1) (n_B + 1)) / 3, with K = sum over the pairs of years i < j of sgn(A_j - A_i) sgn(B_j -
	B_i) (0 when a value is missing), R_j = (n_A + 1 + sum_k sgn(A_j - A_k)) / 2 the rank of the year j in A ((n_A +
	1) / 2 when it is missing), n the years and n_A, n_B the years with a value of each."""
	n = len(years)
	na, nb = len(a), len(b)

	def ranks(x, m):
		return [(m + 1 + sum(_sgn(x.get(y), x.get(k)) for k in years if k in x)) / 2 if y in x else (m + 1) / 2
		        for y in years]
	ra, rb = ranks(a, na), ranks(b, nb)
	k = sum(_sgn(a.get(years[j]), a.get(years[i])) * _sgn(b.get(years[j]), b.get(years[i]))
	        for i in range(n) for j in range(i + 1, n))
	return (k + 4 * sum(x * y for x, y in zip(ra, rb)) - n * (na + 1) * (nb + 1)) / 3


def chi2_p(x, df):
	"""The upper tail of the chi-square of DF (a whole number) degrees of freedom at X: its p-value."""
	if x <= 0:
		return 1.0
	half = x / 2
	if df % 2:  # erfc and the terms of half-integers
		total, k = math.erfc(math.sqrt(half)), 0.5
	else:
		total, k = math.exp(-half), 1.0
	while k < df / 2:  # Q(k + 1, x) = Q(k, x) + x^k e^-x / gamma(k + 1)
		total += math.exp(k * math.log(half) - half - math.lgamma(k + 1))
		k += 1
	return min(total, 1.0)


def _quadratic(m, y):
	"""y' M^-1 y of the symmetric matrix M (a list of rows) by its Cholesky factor; None if M is not positive definite
	(or nearly so: a pivot below HOMOGENEITY_PIVOT, those of these matrices are of the order of 1)."""
	low, x = [], []
	for i, row in enumerate(m):
		new = []
		for j in range(i):
			new.append((row[j] - sum(a * b for a, b in zip(new, low[j]))) / low[j][j])
		pivot = row[i] - sum(a * a for a in new)
		if pivot < HOMOGENEITY_PIVOT:
			return None
		new.append(math.sqrt(pivot))
		x.append((y[i] - sum(a * b for a, b in zip(new, x))) / new[i])
		low.append(new)
	return sum(v * v for v in x)


def homogeneity(scores, variances, covariance, years):
	"""The homogeneity test of van Belle & Hughes (1984) of the S of Mann-Kendall SCORES of several series, their
	VARIANCES and COVARIANCE(i, j), over YEARS years (see the module): {chi2_homogeneity, p_homogeneity (independent series),
	p_homogeneity_corrected (with their correlation; None with fewer than HOMOGENEITY_YEARS years per series, or if it
	cannot be inverted)}. A series whose values are all
	tied has no Z and is left out; the three are None with fewer than 2 series left."""
	used = [i for i, v in enumerate(variances) if v > 0]
	if len(used) < 2:
		return {'chi2_homogeneity': None, 'p_homogeneity': None, 'p_homogeneity_corrected': None}
	z = [scores[i] / math.sqrt(variances[i]) for i in used]
	mean, df = sum(z) / len(z), len(z) - 1
	chi2 = sum((x - mean) ** 2 for x in z)

	def r(a, b):
		i, j = used[a], used[b]
		return 1.0 if a == b else covariance(min(i, j), max(i, j)) / math.sqrt(variances[i] * variances[j])
	if years < HOMOGENEITY_YEARS * len(z):
		return {'chi2_homogeneity': chi2, 'p_homogeneity': chi2_p(chi2, df), 'p_homogeneity_corrected': None}
	contrasts = [[r(a, b) - r(a, 0) - r(0, b) + 1 for b in range(1, len(z))] for a in range(1, len(z))]
	q = _quadratic(contrasts, [x - z[0] for x in z[1:]])
	return {'chi2_homogeneity': chi2, 'p_homogeneity': chi2_p(chi2, df),
	        'p_homogeneity_corrected': None if q is None else chi2_p(q, df)}


def _judged(c, alpha):
	"""{'significant', 'homogeneous'} of the test C (combined_kendall) at ALPHA: p_corrected < ALPHA; and False when the
	homogeneity test finds that the series differ (p_homogeneity_corrected, or p_homogeneity without it), None without
	either."""
	p = c['p_homogeneity'] if c['p_homogeneity_corrected'] is None else c['p_homogeneity_corrected']
	return {'significant': bool(c['p_corrected'] is not None and c['p_corrected'] < alpha),
	        'homogeneous': None if p is None else bool(p >= alpha)}


def combined_kendall(series, min_years=MIN_YEARS):
	"""The Kendall test of a common trend of several SERIES ({name: {year: value}}): the parts of the year of one
	region (the seasonal Kendall test, Hirsch et al. 1982) or the regions of one part (the regional Kendall test,
	Helsel & Frans 2006). S = sum of the S of Mann-Kendall of each series (those with MIN_YEARS years with a value),
	its variance the sum of theirs (corrected for ties; the test of independent series) or, corrected for the
	correlation between the series (that of the months of a year, or of neighbouring regions), the sum of their
	covariances (kendall_covariance, Hirsch & Slack 1984); z = (S - sgn S) / sqrt(variance) (with the correction for
	continuity of Hirsch et al. 1982). The slope is the median of the slopes between the pairs of years of each series
	(not between series: the seasonal or regional Sen slope). {series, n (values), years, S, tau (S / its pairs), z,
	p_independent (independent series), z_corrected, p_corrected (with the covariances), p_ar1 (p_corrected with its z
	divided by sqrt(n/n*) of mk-ar1 at phi, the mean phi of the series), phi, slope, chi2_homogeneity,
	p_homogeneity, p_homogeneity_corrected (whether the series share the trend, see homogeneity)}; None with fewer than
	COMBINED_MIN series."""
	used = {k: {y: v for y, v in s.items() if v is not None and math.isfinite(float(v))} for k, s in series.items()}
	used = {k: s for k, s in used.items() if len(s) >= max(min_years, 2)}
	if len(used) < COMBINED_MIN:
		return None
	years = sorted({y for s in used.values() for y in s})
	scores, variances, pairs, slopes = [], [], 0, []
	for s in used.values():
		pts = sorted(s.items())
		scores.append(sum(_sgn(pts[j][1], pts[i][1]) for i in range(len(pts)) for j in range(i + 1, len(pts))))
		variances.append(_kendall_var([v for _, v in pts]))
		pairs += len(pts) * (len(pts) - 1) // 2
		slopes += [(pts[j][1] - pts[i][1]) / (pts[j][0] - pts[i][0])
		           for i in range(len(pts)) for j in range(i + 1, len(pts))]
	big_s, var, names = sum(scores), sum(variances), list(used)
	covariances = {(i, j): kendall_covariance(used[names[i]], used[names[j]], years)
	               for i in range(len(names)) for j in range(i + 1, len(names))}
	cov = var + 2 * sum(covariances.values())

	def z_of(v):
		return None if v <= 0 else (big_s - (big_s > 0) + (big_s < 0)) / math.sqrt(v)
	z, zc = z_of(var), z_of(cov)
	phis = [p for p in (ar1_phi(list(s), list(s.values()), sen(list(s), list(s.values()))[0]) for s in used.values())
	        if p is not None]
	phi = min(max(sum(max(min(p, AR1_MAX), -AR1_MAX) for p in phis) / len(phis), 0.0), AR1_MAX) if phis else None
	za = None if phi is None or zc is None else zc / math.sqrt(ar1_ratio(max(round(sum(map(len, used.values())) / len(used)), AR1_YEARS), phi))
	return {'series': len(used), 'n': sum(len(s) for s in used.values()), 'years': len(years), 'S': big_s,
	        'tau': big_s / pairs if pairs else None, 'z': z,
	        'p_independent': None if z is None else math.erfc(abs(z) / math.sqrt(2)), 'z_corrected': zc,
	        'p_corrected': None if zc is None else math.erfc(abs(zc) / math.sqrt(2)),
	        'p_ar1': None if za is None else math.erfc(abs(za) / math.sqrt(2)), 'phi': phi,
	        'slope': _median(slopes) if slopes else None,
	        **homogeneity(scores, variances, lambda i, j: covariances[(i, j)], len(years))}


def combined_rows(yearly, step, min_years=MIN_YEARS, alpha=0.05):
	"""The seasonal Kendall test of each region over the parts of STEP (monthly or 16-day) and the regional Kendall
	test of each part over the regions, of YEARLY ([{region, part, year, value}], those of trend_rows):
	{'seasonal': [{region, ...combined_kendall, significant, homogeneous}], 'regional': [{part, key, label, ...}]},
	significant if p_corrected < ALPHA (the test that takes the correlation between the series into account), and not
	homogeneous if the series differ at ALPHA (see homogeneity)."""
	by = {}
	for r in yearly:
		by.setdefault((r['region'], r['part']), {})[r['year']] = r['value']
	regions = sorted({k[0] for k in by})
	parts = sorted({k[1] for k in by})
	out = {'seasonal': [], 'regional': []}
	if len(parts) >= COMBINED_MIN:
		for region in regions:
			c = combined_kendall({p: by[(region, p)] for p in parts if (region, p) in by}, min_years)
			if c:
				out['seasonal'].append(dict({'region': region}, **c, **_judged(c, alpha)))
	if len(regions) >= COMBINED_MIN:
		for part in parts:
			c = combined_kendall({g: by[(g, part)] for g in regions if (g, part) in by}, min_years)
			if c:
				out['regional'].append(dict({'part': part, 'key': part_key(step, part), 'label': part_label(step, part)},
				                            **c, **_judged(c, alpha)))
	return out


def combined_warning(combined):
	"""The warning of the tests COMBINED (combined_rows) with fewer than COMBINED_YEARS years, or None."""
	tests = [k for k in ('seasonal', 'regional') if any(r['years'] < COMBINED_YEARS for r in combined[k])]
	if not tests:
		return None
	years = min(r['years'] for k in tests for r in combined[k])
	return (f"the {' and the '.join(tests)} Kendall test{'s have' if len(tests) > 1 else ' has'} {years} years (fewer than "
	        f'{COMBINED_YEARS}): the covariances that p_corrected uses are unsure, and it can be too low; trust a common '
	        'trend only if p_independent is low too, or give a longer period')


def _list(names, most=3):
	return ', '.join(names[:most]) + (f' and {len(names) - most} more' if len(names) > most else '')


def _p_text(p, alpha, number=lambda v: f'{v:g}'):
	"""P as «p = 0.03», with the digits that tell it from ALPHA (0.0496 is not 0.05)."""
	if p < 0.001:
		return f'p < {number(0.001)}'
	digits = next((d for d in range(2, 8) if p == alpha or (r := float(f'{p:.{d}g}')) != alpha and (r < alpha) == (p < alpha)), 8)
	return f"p = {number(float(f'{p:.{digits}g}'))}"


def _differ(pairs, alpha):
	"""What the PAIRS of regions of a part of the year (region_differences) let say at ALPHA: 'yes' (some difference significant,
	also with mk-ar1 if it has enough years), 'maybe' (only without it), 'no', or None without any tested."""
	found = [r for r in pairs if r['significant']]
	if any(r['p_ar1_adjusted'] is None or r['p_ar1_adjusted'] < alpha for r in found):
		return 'yes'
	return 'maybe' if found else 'no' if any(r['p_adjusted'] is not None for r in pairs) else None


def homogeneity_warning(combined, alpha=0.05):
	"""The warning of the tests COMBINED (combined_rows) whose series do not share the trend (homogeneous False), or
	None. That of the regions whose yearly differences are tested (region_differences in COMBINED) is worded by them at ALPHA."""
	def which(rows, kind, each):
		return f' ({_list([each(r) for r in rows])}; {len(rows)} of {len(combined[kind])} tests)' if len(combined[kind]) > 1 else ''

	def label(r):
		return r['label']
	pairs = {}
	for r in combined.get('region_differences') or []:
		pairs.setdefault(r['part'], []).append(r)
	says = {r.get('part'): _differ(pairs.get(r.get('part'), []), alpha) for r in combined['regional']}
	out = []
	for kind, what, each, rows in (
			('regional', 'regions', label, [r for r in combined['regional'] if r.get('homogeneous') is False and says[r.get('part')] is None]),
			('seasonal', 'parts of the year', lambda r: r['region'], [r for r in combined['seasonal'] if r.get('homogeneous') is False])):
		if rows:
			out.append(f'the {what} do not share the trend that the {kind} Kendall test combines{which(rows, kind, each)}')
	texts = [] if not out else [
		'; '.join(out) + ': the homogeneity test of van Belle and Hughes finds that they differ, so the common trend and '
		'its slope do not describe all of them; read the trend of each one in its own row']
	for say in ('yes', 'maybe', 'no'):
		rows = [r for r in combined['regional'] if says[r.get('part')] == say and (say != 'no' or r.get('homogeneous') is False)]
		if not rows:
			continue
		one = pairs[rows[0]['part']] if len(combined['regional']) == 1 else []
		ps = ''
		if len(one) == 1:
			ps = f" ({_p_text(one[0]['p_adjusted'], alpha)}" + (
				f"; with MK-AR1, {_p_text(one[0]['p_ar1_adjusted'], alpha)}" if one[0]['p_ar1_adjusted'] is not None else '') + ')'
		names = which(rows, 'regional', label)
		texts.append({
			'yes': f'the trends of the regions differ{names}: that of their yearly difference is significant{ps}, so the common trend '
			       'of the regional Kendall test does not describe all of them; read region_differences',
			'maybe': f'the trends of the regions may differ{names}: that of their yearly difference is significant, but it does not hold '
			         f'when each year depends on the one before{ps}. Take it as a hint, not as a difference shown',
			'no': f'the homogeneity test of van Belle and Hughes finds that the regions do not share the trend{names}, but the trend of their '
			      f'yearly difference is not significant{ps}: a difference of their slopes is not shown. That test compares how steady '
			      'the trends are, and a region whose years vary more can come out as different with the same slope'}[say])
	return '; '.join(texts) or None


def regions_note(combined, alpha=0.05, lang='en'):
	"""What the homogeneity test of the regional Kendall test (COMBINED, the result of trend_table or combined_rows) lets say
	of whether the trends of the regions differ at ALPHA, in LANG ('en' or 'es'), for the tools that show it to people: a
	sentence with its limits. With several parts of the year, their p-values are corrected with Holm (1979): of 12 months
	with equal trends, about half of the tables have one below 0.05. None without the test (one region, trends by zones, or no
	series that vary). The p-value is that of _judged. With the trend of their yearly differences (region_differences, of 2 to
	REGIONS_COMPARED regions), what those say (differences_note), which compares the slopes."""
	es = lang == 'es'
	if combined.get('region_differences'):
		return differences_note(combined['region_differences'], alpha, lang, 'regions')
	rows = [r for r in combined.get('regional') or [] if r.get('homogeneous') is not None]
	if not rows:
		return None

	def number(v):
		return f'{v:g}'.replace('.', ',') if es else f'{v:g}'

	def p_text(p):
		return _p_text(p, alpha, number)
	ps = [r['p_homogeneity'] if r.get('p_homogeneity_corrected') is None else r['p_homogeneity_corrected'] for r in rows]
	ps = holm(ps)
	found = [(r, p) for r, p in zip(rows, ps) if p < alpha]
	n, level = max(r['series'] for r in rows), number(alpha)
	if len(rows) == 1:
		which = p_text(ps[0]) + (f', al nivel {level}' if es else f', at the level {level}')
	else:
		cell = importlib.import_module(f'{__package__}.report_es').cell if es else str  # by its name: the QGIS plugin does not have it
		names = ', '.join(cell(r['label']) for r, _ in found)
		which = (f"{len(found)} de {len(rows)} partes del año{f' ({names})' if names else ''}, p corregida de Holm < {level}" if es else
		         f"{len(found)} of {len(rows)} parts of the year{f' ({names})' if names else ''}, Holm-corrected p < {level}")
	test = 'la prueba de homogeneidad de van Belle y Hughes' if es else 'the homogeneity test of van Belle and Hughes'
	limit = ('Esta prueba compara lo constante que es cada tendencia, no su pendiente: ' if es else
	         'This test compares how steady each trend is, not its slope: ')
	if not found:
		return (f'No se demuestra que las tendencias de las {n} zonas sean distintas, sea o no significativa cada una ({test}: {which}); '
		        f'tampoco esto prueba que sean iguales. {limit}dos zonas que suben de forma constante pueden salir iguales aunque una '
		        'suba mucho más deprisa.' if es else
		        f'The trends of the {n} areas are not shown to differ, whether or not each one is significant ({test}: {which}); '
		        f'nor does this prove that they are equal. {limit}two areas that rise steadily can come out as equal even if one rises '
		        'much faster.')
	differ = (('difieren' if es else 'differ') if n == 2 else 'no son todas iguales' if es else 'are not all the same')
	text = (f'{test[0].upper()}{test[1:]} encuentra que las tendencias de las {n} zonas {differ} ({which}). {limit}con la misma pendiente, '
	        'una zona con años más variables puede salir distinta.' if es else
	        f'{test[0].upper()}{test[1:]} finds that the trends of the {n} areas {differ} ({which}). {limit}with the same slope, an area whose '
	        'years vary more can come out as different.')
	phi = statistics.median(r.get('phi') or 0 for r, _ in found)
	if phi >= HOMOGENEITY_PHI:
		text += (f' Además, los años de estas zonas parecen depender del anterior (autocorrelación estimada {number(round(phi, 2))}), y entonces '
		         'la prueba encuentra diferencias de más: tómalo como un indicio.' if es else
		         f' Besides, the years of these areas seem to depend on the one before (estimated autocorrelation {number(round(phi, 2))}), and '
		         'then the test finds too many differences: take it as a hint.')
	if min(r['years'] for r, _ in found) < COMBINED_YEARS:
		text += (f' Con menos de {COMBINED_YEARS} años, es poco segura.' if es else f' With fewer than {COMBINED_YEARS} years, it is unsure.')
	return text


def combined_ar1_warning(combined, alpha=0.05):
	"""The warning of the tests COMBINED (combined_rows) significant at ALPHA with p_corrected and not with p_ar1, or
	None."""
	out = []
	for kind, each in (('seasonal', lambda r: str(r['region'])), ('regional', lambda r: r['label'])):
		rows = [r for r in combined[kind] if r['significant'] and r['p_ar1'] is not None and r['p_ar1'] >= alpha]
		if rows:
			which = f' ({_list([each(r) for r in rows])})' if len(combined[kind]) > 1 else ''
			out.append(f'the common trend of the {kind} Kendall test{which}')
	if not out:
		return None
	return (' and '.join(out) + f' {"is" if len(out) == 1 else "are"} not significant when each year depends on the one before '
	        f'(p_ar1 >= {alpha:g}): {"it rests" if len(out) == 1 else "they rest"} on taking the years as independent')


# Trends by zones -----------------------------------------------------------------------------------------------------

def holm(ps):
	"""The p-values PS (None: not tested, not counted) corrected for their number with Holm (1979): the i-th lowest of m
	times m - i + 1, never lower than the one before it, at most 1."""
	order = sorted((i for i, p in enumerate(ps) if p is not None), key=lambda i: ps[i])
	out, last = [None] * len(ps), 0.0
	for k, i in enumerate(order):
		last = max(last, min(1.0, ps[i] * (len(order) - k)))
		out[i] = last
	return out


def zone_differences(yearly, step, first=None, min_years=MIN_YEARS, alpha=0.05, test='mk', deseasonalize=False):
	"""The trend of the difference between each pair of zones of each feature and part of the year (see the module), of
	YEARLY ([{feature, zone, zone_label, part, year, value}], the values of trend_table with zones): [{region (the feature),
	part, key, label, zone, zone_label, other_zone, other_zone_label, n (years with both), tau, z, p_value, p_adjusted
	(Holm, over the pairs of its feature and part), significant (p_adjusted < ALPHA), slope (of zone minus other_zone, per
	year), intercept, first_year, last_year, n_ratio, r1, p_ar1, phi, p_ar1_adjusted (Holm, of p_ar1)}], the zones in their order. DESEASONALIZE: YEARLY has the months
	of each year (part, 1-12); the difference of a year is that of the months with a value in both zones, each against its
	own mean (deseasonalized_years), so that a month that only one of them has does not look like a difference. Values that
	differ by the rounding only (TIE) are equal."""
	groups = {}
	for r in yearly:
		if r['value'] is not None:
			zones = groups.setdefault((r['feature'], 0 if deseasonalize else r['part']), {})
			zones.setdefault((r['zone'], r['zone_label']), {})[r['year'], r['part']] = r['value']
	out = []
	for (feature, part), zones in sorted(groups.items()):
		names = sorted(zones)
		rows = []
		for i, a in enumerate(names):
			for b in names[i + 1:]:
				pair = [{'region': feature, 'part': p, 'year': y,
				         'value': 0.0 if _tied(zones[a][y, p], zones[b][y, p]) else zones[a][y, p] - zones[b][y, p]}
				        for y, p in sorted(set(zones[a]) & set(zones[b]))]
				if deseasonalize:
					pair = deseasonalized_years(pair)
				for t in trend_rows(pair, step, first, min_years, alpha, test, change=False):
					rows.append({**{k: t[k] for k in ('region', 'part', 'key', 'label')}, 'zone': a[0], 'zone_label': a[1],
					             'other_zone': b[0], 'other_zone_label': b[1],
					             **{k: v for k, v in t.items() if k not in ('region', 'part', 'key', 'label')}})
		for r, p in zip(rows, holm([r['p_value'] for r in rows])):
			r['p_adjusted'] = p
			r['significant'] = bool(p is not None and p < alpha)
		for r, p in zip(rows, holm([r['p_ar1'] for r in rows])):
			r['p_ar1_adjusted'] = p
		out += rows
	return out


REGIONS_COMPARED = 4  # features whose trends are compared in pairs (6): with more, the homogeneity test alone


def region_differences(yearly, step, first=None, min_years=MIN_YEARS, alpha=0.05, test='mk', deseasonalize=False):
	"""zone_differences between the regions of YEARLY ([{region, part, year, value}]), 2 to REGIONS_COMPARED of them: [{region,
	other_region, part, key, label, n, ... p_ar1_adjusted}], of region minus other_region, Holm over all the pairs and parts of
	the year, since a single answer is read from them (by parts alone, 2 regions with the same trends differed in some month in 34 %
	of the simulations); [] with fewer regions or more, or with two of the same name, which cannot be told apart. The regions are in
	the order of the table of trend_rows, that of their names."""
	names = sorted({r['region'] for r in yearly})
	if not 2 <= len(names) <= REGIONS_COMPARED or len({(r['region'], r['year'], r['part']) for r in yearly}) < len(yearly):
		return []
	rows = zone_differences([dict(r, feature='', zone=names.index(r['region']), zone_label=r['region']) for r in yearly],
	                        step, first, min_years, alpha, test, deseasonalize)
	for r, p, ar1 in zip(rows, holm([r['p_value'] for r in rows]), holm([r['p_ar1'] for r in rows])):
		r.update(p_adjusted=p, significant=bool(p is not None and p < alpha), p_ar1_adjusted=ar1)
	return [{'region': r['zone_label'], 'other_region': r['other_zone_label'],
	         **{k: v for k, v in r.items() if k not in ('region', 'zone', 'zone_label', 'other_zone', 'other_zone_label')}}
	        for r in rows]


ZONE_MIN_PERCENT = 1.0  # % of the area of the zones of a feature, and
ZONE_MIN_PIXELS = 30    # pixels of the map of the zones, that a zone needs to be compared with the others. Conventions, not tests,
# fixed before any result (30 pixels of CORINE, of 100 m, are about its minimum mapping unit, 25 ha)


def zone_sizes(areas, pixel, all_pairs=False):
	"""The size of the zones of each feature, of their hectares AREAS ({feature: {zone: ha}}) on a map of pixels of PIXEL m: {feature:
	{zone: {'zone_ha', 'zone_percent' (of the area of the zones of the feature), 'small' (under ZONE_MIN_PERCENT or
	ZONE_MIN_PIXELS), 'compared' (False in the small ones, unless ALL_PAIRS or fewer than two zones would be left)}}}."""
	least, out = ZONE_MIN_PIXELS * (float(pixel) ** 2 / 1e4), {}
	for feature, zones in areas.items():
		total = sum(zones.values())
		small = {z for z, ha in zones.items() if ha < least * (1 - 1e-6) or 100 * ha < ZONE_MIN_PERCENT * total}
		keep = all_pairs or len(zones) - len(small) < 2
		out[feature] = {z: {'zone_ha': ha, 'zone_percent': 100 * ha / total if total else None, 'small': z in small,
		                    'compared': keep or z not in small} for z, ha in zones.items()}
	return out


def _size(v):
	return f'{v:,.0f}' if v >= 100 else f'{v:.2g}' if v < 10 else f'{v:.3g}'


def small_zones_warning(small, option=True):
	"""The warning of the SMALL zones ([{region, zone_label, zone_ha, zone_percent, compared}], all compared or none), or None. OPTION: say how to
	compare them too (the tools whose zones take all_pairs)."""
	if not small:
		return None
	several = len({r['region'] for r in small}) > 1
	names = '; '.join((f"{r['region']}: " if several else '') + f"{r['zone_label']} ({_size(r['zone_ha'])} ha, {_size(r['zone_percent'])} %)"
	                  for r in small[:MAX_PAIRS]) + (f'; and {len(small) - MAX_PAIRS} more' if len(small) > MAX_PAIRS else '')
	rule = f'under {ZONE_MIN_PERCENT:g} % of the area of the zones or under {ZONE_MIN_PIXELS} pixels of their map'
	if all(r['compared'] for r in small):
		return f'small zones ({rule}): {names}. They are compared with the others all the same: read their trends with care'
	return (f'small zones ({rule}), left out of the comparison of the trends but not of the table: {names}. Each zone more makes the '
	        'correction of the other pairs stricter' + ('. To compare them too, decide it before looking at the p-values: "all_pairs": '
	                                                   'true in zones' if option else ''))


def zones_ar1_warning(differences, alpha=0.05):
	"""The warning of the DIFFERENCES between zones (zone_differences) significant at ALPHA that are not with mk-ar1, or None."""
	found = [r for r in differences if r['significant']]
	lost = [r for r in found if r['p_ar1_adjusted'] is not None and r['p_ar1_adjusted'] >= alpha]
	if not lost:
		return None
	which = 'the only significant difference' if len(found) == 1 else f'{len(lost)} of the {len(found)} significant differences'
	return (f"{which} between the trends of the zones {'does' if len(lost) == 1 else 'do'} not resist MK-AR1 "
	        f'(p_ar1_adjusted >= {alpha:g}), which takes into account that each year depends on the one before')


MAX_PAIRS = 4  # pairs of zones that the note names


def _too_few_years(tested, alpha, together=False):
	"""Whether no pair of TESTED (rows of zone_differences) could be significant with the Mann-Kendall test, even if its
	differences always rose: the lowest p-value of their years, times the pairs of their feature and part (of all the parts, if they are
	corrected TOGETHER), is ALPHA or more."""
	pairs = {}
	for r in tested:
		if any(r.get(k) not in (None, '') for k in ('n_ratio', 'r1')):  # another test
			return False
		pairs.setdefault((r['region'], None if together else r['part']), []).append(int(float(r['n'])))

	def lowest(n):
		return mann_kendall(list(range(n)), list(range(n)))[3]
	return all((lowest(max(n)) or 0) * len(n) >= alpha for n in pairs.values())


def zones_note(differences, alpha=0.05, lang='en'):
	"""What the trends of the zones let say of their DIFFERENCES (zone_differences), in LANG ('en' or 'es')."""
	return differences_note(differences, alpha, lang)


def differences_note(differences, alpha=0.05, lang='en', what='zones'):
	"""zones_note of the DIFFERENCES between zones, or between the regions of region_differences (WHAT 'regions'). It
	also says which of the significant ones do not hold with mk-ar1 (the trend «may differ» if none does): in the tools that
	show the note apart from the warnings (zones_ar1_warning), it is all that is read."""
	es, regions = lang == 'es', what == 'regions'
	one, many = (('región', 'regiones') if regions else ('zona', 'zonas')) if es else ('region', 'regions') if regions else ('zone', 'zones')
	if regions:  # as the pairs of zones of a single feature
		differences = [dict(r, region='', zone_label=r['region'], other_zone_label=r['other_region']) for r in differences]
	tested = [r for r in differences if r['p_adjusted'] is not None]

	def number(v):
		return f'{v:g}'.replace('.', ',') if es else f'{v:g}'
	level = number(alpha)
	if not differences:
		return ('No hay dos zonas con valores en una misma región: no hay nada que comparar.' if es else
		        'No region has two zones with values: there is nothing to compare.')
	if not tested:
		return (f'Las tendencias de las {many} no se pueden comparar: no hay dos {many} con bastantes años en común.' if es else
		        f'The trends of the {many} cannot be compared: no two {many} have enough years in common.')
	found = [r for r in tested if r['significant']]
	unknown = [r for r in found if r.get('p_ar1_adjusted', 1) is None]  # too few years for mk-ar1 (not in the results of old versions)
	lost = [r for r in found if r.get('p_ar1_adjusted') is not None and r['p_ar1_adjusted'] >= alpha]
	groups = len({(r['region'], r['part']) for r in tested})  # each feature and part of the year, tested apart
	how = (f'prueba de la tendencia de su diferencia cada año, p corregida de Holm < {level}' if es else
	       f'test of the trend of their yearly difference, Holm-corrected p < {level}')
	if regions and len(tested) == 1:  # a place and its control: the p-value itself, without any correction
		p = _p_text(tested[0]['p_adjusted'], alpha, number)
		how = (f'prueba de la tendencia de su diferencia cada año: {p}, al nivel {level}' if es else
		       f'test of the trend of their yearly difference: {p}, at the level {level}')
	of = (f"{len(found)} de {len(tested)} {'par' if len(tested) == 1 else 'pares'} de {many}" if es else
	      f"{len(found)} of {len(tested)} pair{'' if len(tested) == 1 else 's'} of {many}")
	if groups > 1:  # the correction is of the pairs of each one (of the regions, of all of them)
		of = (f'{len(found)} de {len(tested)} comparaciones' if es else f'{len(found)} of {len(tested)} comparisons')
	if not found and _too_few_years(tested, alpha, regions):
		return (f'Hay pocos años para saber si la tendencia cambia entre {many} ({of}): ni la diferencia más clara saldría '
		        f'significativa. Que una {one} tenga una tendencia significativa y otra no, no es prueba de una diferencia.' if es else
		        f'There are too few years to know whether the trend differs between {many} ({of}): not even the clearest '
		        f'difference would be significant. A significant trend in one {one} and not in another is not evidence of a '
		        'difference.')
	if not found:
		return (f'No se demuestra que la tendencia cambie entre {many} ({of}; {how}). Que una {one} tenga una tendencia '
		        'significativa y otra no, no es prueba de una diferencia; tampoco esto prueba que sean iguales.' if es else
		        f'The trend is not shown to differ between {many} ({of}; {how}). A significant trend in one {one} and not in '
		        'another is not evidence of a difference; nor does this prove that they are equal.')
	if es:  # the names of the zones and of the parts of the year, as in the reports
		cell = importlib.import_module(f'{__package__}.report_es').cell  # by its name: the QGIS plugin does not have it
	else:
		cell = str
	shown = str if regions else cell  # the names of the regions are the user's

	def name(r):  # of a pair: its feature and part of the year, if there are several
		where = [r['region']] if len({x['region'] for x in tested}) > 1 else []
		where += [cell(r['label'])] if len({x['part'] for x in tested}) > 1 else []
		pair = f"{shown(r['zone_label'])} {'y' if es else 'and'} {shown(r['other_zone_label'])}"
		return f"{', '.join(where)}: {pair}" if where else pair

	def listed(rows):
		return '; '.join(name(r) for r in rows[:MAX_PAIRS]) + (
			'' if len(rows) <= MAX_PAIRS else f"; {'y' if es else 'and'} {len(rows) - MAX_PAIRS} {'más' if es else 'more'}")
	rest = '' if len(found) == len(tested) else f' De los demás pares no se demuestra, aunque una {one} tenga una tendencia ' \
		'significativa y la otra no.' if es else f' In the other pairs it is not shown, even if the trend of one {one} is ' \
		'significant and that of the other is not.'
	if lost:
		p = f", {_p_text(lost[0]['p_ar1_adjusted'], alpha, number)}" if len(found) == 1 else ''
		which = '' if len(lost) == len(found) else f' ({listed(lost)})'
		some = '' if not which else f' en {len(lost)} de ellos' if es else f' in {len(lost)} of them'
		rest = (f' Pero la diferencia no se sostiene{some} si cada año depende del anterior (MK-AR1{p}){which}: tómala como un indicio, no como '
		        'una diferencia demostrada.' if es else
		        f' But the difference does not hold{some} when each year depends on the one before (MK-AR1{p}){which}: take it as a hint, not '
		        'as a difference shown.') + rest
	if unknown:
		rest = (f' Con menos de {AR1_YEARS} años no se puede comprobar si se sostiene cuando cada año depende del anterior (MK-AR1).' if es else
		        f' With fewer than {AR1_YEARS} years, whether it holds when each year depends on the one before (MK-AR1) cannot be checked.') + rest
	if groups > 1 and not regions:
		chance = f"{float(f'{alpha * groups:.2g}'):g}"
		rest += (f" Cada polígono y parte del año se prueba aparte: de {groups}, en hasta unos {chance.replace('.', ',')} saldría "
		         'alguna diferencia solo por azar.' if es else f' Each feature and part of the year is tested apart: of {groups}, up '
		         f'to about {chance} would show some difference by chance alone.')
	if lost and len(lost) == len(found):
		return (f'La tendencia podría ser distinta en {of} ({how}): {listed(found)}.' if es else
		        f'The trend may differ in {of} ({how}): {listed(found)}.') + rest
	return (f'La tendencia es distinta en {of} ({how}): {listed(found)}.' if es else
	        f'The trend differs in {of} ({how}): {listed(found)}.') + rest


# Comparison of periods ----------------------------------------------------------------------------------------------

def profile(reference, other):
	"""Mean of each region and part over the years of the REFERENCE and OTHER periods ([{region, part, year,
	value}] each), and their standard deviation between the years (sample, n - 1; None with fewer than two):
	[{region, part, reference, other, difference, std_reference, std_other, n_reference, n_other}] and, when the rows
	have their coverage, coverage_reference and coverage_other: its mean over the years with a value of each period."""
	def sd(v):
		m = sum(v) / len(v)
		return (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5 if len(v) > 1 else None

	def covers(rows):
		acc = {}
		for r in rows:
			if r['value'] is not None and r.get('coverage') is not None:
				acc.setdefault((r['region'], r['part']), []).append(r['coverage'])
		return {k: sum(v) / len(v) for k, v in acc.items()}

	def means(rows):
		acc = {}
		for r in rows:
			if r['value'] is not None:
				acc.setdefault((r['region'], r['part']), []).append(r['value'])
		return {k: (sum(v) / len(v), len(v), sd(v)) for k, v in acc.items()}

	ref, oth = means(reference), means(other)
	seen = [covers(rows) for rows in (reference, other)] if any('coverage' in r for r in reference + other) else None
	keys = sorted(set(ref) | set(oth) | {(r['region'], r['part']) for r in reference + other})
	out = []
	for region, part in keys:
		a, na, sa = ref.get((region, part), (None, 0, None))
		b, nb, sb = oth.get((region, part), (None, 0, None))
		out.append({'region': region, 'part': part, 'reference': a, 'other': b,
		            'difference': None if a is None or b is None else b - a, 'std_reference': sa, 'std_other': sb,
		            'n_reference': na, 'n_other': nb, **({} if seen is None else {
			            'coverage_reference': seen[0].get((region, part)), 'coverage_other': seen[1].get((region, part))})})
	return out


def yearly_values(rows):
	"""The value of each year of both periods of a comparison (ROWS of services.compare_series) of a single part of the
	year, what its chart draws: [{region, period, year, value, coverage, low_coverage}] (the last two only where the row
	has them)."""
	keys = ('region', 'period', 'year', 'value', 'coverage', 'low_coverage')
	return [{k: r[k] for k in keys if k in r} for r in rows if r.get('value') is not None]
