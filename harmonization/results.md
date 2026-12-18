# Harmonization of Landsat Collection 2: results of fit_c2.py

## ETM+/OLI

7911 pairs one day apart, 6853 kept after the screening, at 829 points of 14 biomes; years 2013-2016.

Bias (y minus harmonized x) / RMSD of the reflectance, held-out points:

| function | blue | green | red | nir | swir1 | swir2 |
|---|---|---|---|---|---|---|
| OLS | +0.0000 / 0.0102 | +0.0000 / 0.0104 | +0.0000 / 0.0113 | +0.0000 / 0.0231 | +0.0000 / 0.0217 | +0.0000 / 0.0166 |
| RMA | +0.0000 / 0.0103 | +0.0000 / 0.0104 | +0.0000 / 0.0113 | +0.0000 / 0.0233 | +0.0000 / 0.0217 | +0.0000 / 0.0166 |
| none | -0.0053 / 0.0118 | -0.0021 / 0.0110 | -0.0051 / 0.0129 | +0.0104 / 0.0253 | -0.0011 / 0.0219 | -0.0003 / 0.0173 |
| Roy et al. 2016 (OLS) | +0.0038 / 0.0115 | +0.0032 / 0.0126 | -0.0003 / 0.0124 | +0.0077 / 0.0269 | -0.0001 / 0.0236 | -0.0011 / 0.0180 |

NDVI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.16, 0.11, 0.18, 0.23, 0.31, 0.39, 0.48, 0.57, 0.68, 0.79, 0.92):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0031 | 0.0066 | -0.014 | -0.014 | -0.008 | -0.002 | +0.002 | +0.007 | +0.008 | +0.004 | -0.002 | -0.006 |
| RMA | -0.0025 | 0.0077 | -0.015 | -0.011 | -0.003 | +0.004 | +0.007 | +0.010 | +0.008 | +0.004 | -0.005 | -0.010 |
| none | +0.0313 | 0.0344 | +0.023 | +0.030 | +0.040 | +0.047 | +0.048 | +0.049 | +0.044 | +0.036 | +0.021 | +0.007 |
| Roy et al. 2016 (OLS) | +0.0127 | 0.0173 | -0.005 | -0.012 | -0.010 | -0.004 | +0.007 | +0.018 | +0.025 | +0.029 | +0.032 | +0.031 |

NBR: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.43, -0.09, -0.04, 0.01, 0.07, 0.15, 0.24, 0.36, 0.49, 0.62, 0.82):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0017 | 0.0075 | -0.015 | -0.008 | -0.009 | -0.008 | -0.002 | -0.008 | +0.002 | +0.002 | +0.009 | +0.012 |
| RMA | -0.0012 | 0.0042 | -0.011 | -0.006 | -0.006 | -0.004 | -0.001 | -0.001 | +0.003 | +0.001 | +0.005 | +0.005 |
| none | +0.0129 | 0.0148 | +0.017 | +0.020 | +0.019 | +0.021 | +0.024 | +0.014 | +0.017 | +0.008 | +0.005 | -0.003 |
| Roy et al. 2016 (OLS) | +0.0187 | 0.0205 | -0.013 | -0.003 | -0.004 | -0.005 | +0.006 | +0.004 | +0.023 | +0.033 | +0.051 | +0.062 |

NDMI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.42, -0.18, -0.14, -0.11, -0.08, -0.04, 0.02, 0.10, 0.20, 0.32, 0.62):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0011 | 0.0073 | -0.010 | -0.007 | -0.008 | -0.005 | -0.008 | -0.007 | +0.002 | +0.005 | +0.010 | +0.010 |
| RMA | -0.0008 | 0.0037 | -0.002 | -0.003 | -0.006 | -0.002 | -0.005 | -0.005 | +0.003 | +0.004 | +0.006 | +0.001 |
| none | +0.0209 | 0.0212 | +0.024 | +0.020 | +0.017 | +0.022 | +0.018 | +0.019 | +0.026 | +0.025 | +0.025 | +0.016 |
| Roy et al. 2016 (OLS) | +0.0162 | 0.0191 | -0.021 | -0.003 | -0.003 | -0.001 | -0.001 | +0.003 | +0.018 | +0.031 | +0.047 | +0.061 |

EVI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.09, 0.07, 0.10, 0.14, 0.17, 0.21, 0.25, 0.30, 0.38, 0.48, 0.86):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | +0.0002 | 0.0059 | -0.012 | -0.008 | -0.007 | -0.002 | -0.001 | -0.000 | +0.007 | -0.000 | +0.001 | +0.020 |
| RMA | +0.0013 | 0.0061 | -0.013 | -0.007 | -0.004 | +0.001 | +0.002 | +0.004 | +0.011 | +0.001 | +0.002 | +0.016 |
| none | +0.0224 | 0.0226 | +0.014 | +0.019 | +0.020 | +0.024 | +0.025 | +0.024 | +0.030 | +0.020 | +0.017 | +0.031 |
| Roy et al. 2016 (OLS) | +0.0174 | 0.0174 | -0.004 | -0.005 | -0.005 | +0.002 | +0.006 | +0.010 | +0.020 | +0.021 | +0.032 | +0.069 |

Score (mean absolute bias of the deciles of NDVI and NBR): OLS 0.0071, RMA 0.0060, none 0.0246, Roy et al. 2016 (OLS) 0.0189. Chosen: **RMA**.

| band | slope | 95 % | intercept | 95 % |
|---|---|---|---|---|
| blue | 0.9663 | [0.9414, 0.9872] | -0.0032 | [-0.0047, -0.0019] |
| green | 0.9669 | [0.9545, 0.9803] | +0.0010 | [-0.0002, +0.0021] |
| red | 0.9668 | [0.9564, 0.9771] | -0.0013 | [-0.0022, -0.0003] |
| nir | 1.0225 | [1.0014, 1.0437] | +0.0048 | [-0.0003, +0.0096] |
| swir1 | 0.9883 | [0.9775, 0.9995] | +0.0018 | [-0.0013, +0.0046] |
| swir2 | 0.9710 | [0.9626, 0.9799] | +0.0048 | [+0.0033, +0.0064] |

By biome, NDVI and NBR bias without harmonization and with RMA (held out; unweighted means of the pairs):

| biome | pairs | points | NDVI none | NDVI RMA | NBR none | NBR RMA |
|---|---|---|---|---|---|---|
| 1 Tropical & Subtropical Moist Broadleaf Forests | 126 | 23 | +0.0241 | -0.0029 | +0.0107 | +0.0051 |
| 2 Tropical & Subtropical Dry Broadleaf Forests | 220 | 28 | +0.0454 | +0.0105 | +0.0215 | +0.0046 |
| 3 Tropical & Subtropical Coniferous Forests | 426 | 34 | +0.0375 | +0.0020 | +0.0182 | +0.0028 |
| 4 Temperate Broadleaf & Mixed Forests | 671 | 95 | +0.0272 | -0.0025 | +0.0091 | -0.0009 |
| 5 Temperate Conifer Forests | 712 | 95 | +0.0277 | -0.0061 | +0.0143 | +0.0023 |
| 6 Boreal Forests/Taiga | 762 | 138 | +0.0301 | -0.0022 | +0.0071 | +0.0001 |
| 7 Tropical & Subtropical Grasslands, Savannas & Shrublands | 418 | 38 | +0.0441 | +0.0072 | +0.0250 | +0.0043 |
| 8 Temperate Grasslands, Savannas & Shrublands | 976 | 96 | +0.0340 | -0.0040 | +0.0166 | -0.0039 |
| 9 Flooded Grasslands & Savannas | 343 | 45 | +0.0393 | +0.0056 | +0.0208 | +0.0077 |
| 10 Montane Grasslands & Shrublands | 521 | 48 | +0.0294 | -0.0105 | +0.0214 | -0.0025 |
| 11 Tundra | 364 | 65 | +0.0477 | +0.0106 | +0.0144 | -0.0016 |
| 12 Mediterranean Forests, Woodlands & Scrub | 737 | 66 | +0.0420 | +0.0058 | +0.0176 | -0.0013 |
| 13 Deserts & Xeric Shrublands | 540 | 47 | +0.0294 | -0.0100 | +0.0167 | -0.0087 |
| 14 Mangroves | 37 | 11 | +0.0244 | -0.0054 | +0.0050 | +0.0080 |

By year (unweighted means of the pairs):

| year | pairs | NDVI none | NDVI RMA |
|---|---|---|---|
| 2013 | 1384 | +0.0322 | -0.0028 |
| 2014 | 1827 | +0.0347 | -0.0010 |
| 2015 | 1816 | +0.0346 | -0.0005 |
| 2016 | 1826 | +0.0354 | -0.0000 |

## TM/ETM+

10507 pairs one day apart, 9775 kept after the screening, at 891 points of 14 biomes; years 1999-2011.

Bias (y minus harmonized x) / RMSD of the reflectance, held-out points:

| function | blue | green | red | nir | swir1 | swir2 |
|---|---|---|---|---|---|---|
| OLS | -0.0000 / 0.0109 | -0.0000 / 0.0115 | -0.0000 / 0.0120 | +0.0000 / 0.0219 | +0.0000 / 0.0215 | +0.0000 / 0.0163 |
| RMA | -0.0000 / 0.0110 | -0.0000 / 0.0115 | -0.0000 / 0.0121 | +0.0000 / 0.0222 | -0.0000 / 0.0216 | -0.0000 / 0.0163 |
| none | -0.0037 / 0.0120 | -0.0076 / 0.0147 | -0.0036 / 0.0125 | -0.0008 / 0.0222 | -0.0032 / 0.0221 | -0.0009 / 0.0164 |

NDVI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.16, 0.10, 0.15, 0.21, 0.27, 0.35, 0.44, 0.54, 0.64, 0.76, 0.92):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0015 | 0.0092 | -0.006 | -0.011 | -0.012 | -0.016 | -0.008 | -0.009 | +0.002 | +0.001 | +0.012 | +0.015 |
| RMA | -0.0010 | 0.0061 | -0.006 | -0.007 | -0.007 | -0.009 | -0.004 | -0.006 | +0.004 | -0.000 | +0.008 | +0.010 |
| none | +0.0148 | 0.0139 | -0.001 | +0.001 | +0.004 | +0.004 | +0.010 | +0.010 | +0.023 | +0.022 | +0.029 | +0.034 |

NBR: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.39, -0.09, -0.04, 0.01, 0.07, 0.15, 0.24, 0.36, 0.48, 0.60, 0.90):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0006 | 0.0067 | -0.010 | -0.005 | -0.007 | +0.002 | -0.010 | -0.004 | -0.004 | +0.006 | +0.008 | +0.011 |
| RMA | -0.0003 | 0.0037 | -0.005 | -0.004 | -0.003 | +0.005 | -0.005 | -0.001 | -0.003 | +0.005 | +0.003 | +0.003 |
| none | -0.0001 | 0.0031 | -0.004 | -0.001 | -0.002 | +0.006 | -0.004 | -0.001 | -0.004 | +0.004 | +0.002 | +0.002 |

NDMI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.41, -0.20, -0.15, -0.12, -0.09, -0.04, 0.01, 0.09, 0.18, 0.30, 0.83):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | +0.0002 | 0.0069 | -0.013 | -0.007 | -0.003 | -0.006 | -0.005 | -0.004 | +0.002 | +0.004 | +0.012 | +0.014 |
| RMA | +0.0002 | 0.0028 | -0.004 | -0.002 | -0.001 | -0.004 | -0.003 | -0.001 | +0.003 | +0.002 | +0.006 | +0.003 |
| none | +0.0044 | 0.0043 | +0.001 | +0.003 | +0.005 | +0.001 | +0.002 | +0.004 | +0.007 | +0.006 | +0.010 | +0.006 |

EVI: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean (each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in each decile is weighted; the edges without harmonization: -0.08, 0.07, 0.09, 0.12, 0.15, 0.19, 0.24, 0.28, 0.35, 0.44, 0.94):

| function | overall | mean |decile| | d1 | d2 | d3 | d4 | d5 | d6 | d7 | d8 | d9 | d10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLS | -0.0009 | 0.0057 | -0.005 | -0.006 | -0.006 | -0.007 | -0.009 | +0.001 | -0.004 | +0.001 | +0.000 | +0.017 |
| RMA | +0.0002 | 0.0043 | -0.005 | -0.004 | -0.002 | -0.004 | -0.006 | +0.004 | -0.001 | +0.003 | -0.001 | +0.013 |
| none | +0.0058 | 0.0061 | -0.003 | -0.001 | +0.002 | +0.000 | -0.001 | +0.009 | +0.004 | +0.009 | +0.009 | +0.022 |

Score (mean absolute bias of the deciles of NDVI and NBR): OLS 0.0080, RMA 0.0049, none 0.0085. Chosen: **RMA**.

| band | slope | 95 % | intercept | 95 % |
|---|---|---|---|---|
| blue | 0.9548 | [0.9363, 0.9766] | -0.0007 | [-0.0019, +0.0003] |
| green | 0.9337 | [0.9178, 0.9517] | -0.0010 | [-0.0025, +0.0003] |
| red | 1.0040 | [0.9945, 1.0171] | -0.0040 | [-0.0052, -0.0030] |
| nir | 1.0012 | [0.9869, 1.0174] | -0.0011 | [-0.0046, +0.0024] |
| swir1 | 0.9828 | [0.9745, 0.9915] | +0.0009 | [-0.0014, +0.0034] |
| swir2 | 0.9914 | [0.9836, 0.9990] | +0.0005 | [-0.0009, +0.0019] |

By biome, NDVI and NBR bias without harmonization and with RMA (held out; unweighted means of the pairs):

| biome | pairs | points | NDVI none | NDVI RMA | NBR none | NBR RMA |
|---|---|---|---|---|---|---|
| 1 Tropical & Subtropical Moist Broadleaf Forests | 200 | 29 | +0.0194 | +0.0006 | -0.0020 | -0.0015 |
| 2 Tropical & Subtropical Dry Broadleaf Forests | 383 | 30 | +0.0112 | -0.0039 | -0.0022 | -0.0029 |
| 3 Tropical & Subtropical Coniferous Forests | 635 | 40 | +0.0125 | -0.0052 | +0.0004 | +0.0003 |
| 4 Temperate Broadleaf & Mixed Forests | 964 | 103 | +0.0190 | +0.0013 | +0.0009 | +0.0010 |
| 5 Temperate Conifer Forests | 1136 | 106 | +0.0201 | +0.0009 | +0.0012 | +0.0018 |
| 6 Boreal Forests/Taiga | 1035 | 139 | +0.0311 | +0.0086 | +0.0024 | +0.0033 |
| 7 Tropical & Subtropical Grasslands, Savannas & Shrublands | 471 | 37 | +0.0068 | -0.0078 | -0.0040 | -0.0045 |
| 8 Temperate Grasslands, Savannas & Shrublands | 1439 | 105 | +0.0102 | -0.0027 | -0.0004 | -0.0011 |
| 9 Flooded Grasslands & Savannas | 523 | 53 | +0.0113 | -0.0046 | -0.0020 | -0.0022 |
| 10 Montane Grasslands & Shrublands | 702 | 58 | +0.0030 | -0.0055 | -0.0003 | -0.0014 |
| 11 Tundra | 375 | 61 | +0.0217 | +0.0052 | +0.0012 | +0.0012 |
| 12 Mediterranean Forests, Woodlands & Scrub | 1281 | 78 | +0.0077 | -0.0048 | -0.0020 | -0.0029 |
| 13 Deserts & Xeric Shrublands | 613 | 43 | +0.0004 | -0.0072 | -0.0014 | -0.0031 |
| 14 Mangroves | 18 | 9 | +0.0294 | +0.0114 | +0.0309 | +0.0320 |

By year (unweighted means of the pairs):

| year | pairs | NDVI none | NDVI RMA |
|---|---|---|---|
| 1999 | 509 | +0.0074 | -0.0075 |
| 2000 | 779 | +0.0095 | -0.0040 |
| 2001 | 869 | +0.0086 | -0.0054 |
| 2002 | 521 | +0.0074 | -0.0071 |
| 2003 | 304 | +0.0143 | -0.0011 |
| 2004 | 661 | +0.0100 | -0.0050 |
| 2005 | 650 | +0.0115 | -0.0038 |
| 2006 | 847 | +0.0144 | -0.0005 |
| 2007 | 821 | +0.0147 | -0.0013 |
| 2008 | 800 | +0.0147 | -0.0002 |
| 2009 | 1163 | +0.0165 | +0.0003 |
| 2010 | 974 | +0.0201 | +0.0035 |
| 2011 | 877 | +0.0208 | +0.0038 |

## TM/OLI (composition)

| band | slope | intercept |
|---|---|---|
| blue | 0.9226 | -0.0039 |
| green | 0.9028 | +0.0000 |
| red | 0.9707 | -0.0052 |
| nir | 1.0237 | +0.0037 |
| swir1 | 0.9713 | +0.0027 |
| swir2 | 0.9626 | +0.0053 |
