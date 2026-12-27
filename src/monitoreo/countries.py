"""The names of the countries and territories, in English and Spanish, by their ISO 3166-1 alpha-3 code (ISO3), for the
protected areas of WDPA, which give only the code. Without Earth Engine.

The names are those of the Unicode Common Locale Data Repository (CLDR) 49.1.0, https://cldr.unicode.org (Unicode
License v3, https://www.unicode.org/license.txt); ABNJ (the high seas) is a code of WDPA, not of ISO. The names and
borders of a territory here are not a position of MonitorEO on its status."""

# The licence of the names (CLDR):
#
# UNICODE LICENSE V3
#
# COPYRIGHT AND PERMISSION NOTICE
#
# Copyright © 2001–2026 Unicode, Inc.
#
# NOTICE TO USER: Carefully read the following legal agreement. BY
# DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
# SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
# TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
# DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.
#
# Permission is hereby granted, free of charge, to any person obtaining a
# copy of data files and any associated documentation (the "Data Files") or
# software and any associated documentation (the "Software") to deal in the
# Data Files or Software without restriction, including without limitation
# the rights to use, copy, modify, merge, publish, distribute, and/or sell
# copies of the Data Files or Software, and to permit persons to whom the
# Data Files or Software are furnished to do so, provided that either (a)
# this copyright and permission notice appear with all copies of the Data
# Files or Software, or (b) this copyright and permission notice appear in
# associated Documentation.
#
# THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
# KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
# THIRD PARTY RIGHTS.
#
# IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
# BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
# OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
# WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
# ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
# FILES OR SOFTWARE.
#
# Except as contained in this notice, the name of a copyright holder shall
# not be used in advertising or otherwise to promote the sale, use or other
# dealings in these Data Files or Software without prior written
# authorization of the copyright holder.
#
# SPDX-License-Identifier: Unicode-3.0
#
# ----------------------------------------------------------------------
#
# Additional Licenses
#
# This section contains software notices and/or additional terms for
# licensed components included within the CLDR repository.
#
# ----------------------------------------------------------------------
#
# Unicode Technical Standard #35, Unicode Common Locale Data & Rules (CLDR)
# made available in this repository is protected by copyright, and
# permission must be obtained from Unicode, Inc. prior to any
# reproduction, modification, or other use not permitted by the Unicode
# Terms of Use <https://www.unicode.org/copyright.html>. Specifically, you
# may make copies of this publication and may annotate and translate it
# solely for personal or internal business purposes and not for public
# distribution, provided that any such permitted copies and modifications
# fully reproduce all copyright and other legal notices contained in the
# original. You may not make copies of or modifications to this
# publication for public distribution, or incorporate it in whole or in
# part into any product or publication without the express written
# permission of Unicode. Notwithstanding the foregoing, you may within
# this repository provide comments and propose changes to this standard
# and may make copies/forks solely for such purposes provided that you
# reproduce this copyright notice and these terms of use in any such
# copy/fork.

NAMES = {code: (en, es) for code, en, es in (line.split('|') for line in """\
ABNJ|Areas beyond national jurisdiction|Zonas fuera de la jurisdicción nacional
ABW|Aruba|Aruba
AFG|Afghanistan|Afganistán
AGO|Angola|Angola
AIA|Anguilla|Anguila
ALA|Åland Islands|Islas Aland
ALB|Albania|Albania
AND|Andorra|Andorra
ARE|United Arab Emirates|Emiratos Árabes Unidos
ARG|Argentina|Argentina
ARM|Armenia|Armenia
ASC|Ascension Island|Isla de la Ascensión
ASM|American Samoa|Samoa Americana
ATA|Antarctica|Antártida
ATF|French Southern and Antarctic Lands|Territorios Australes Franceses
ATG|Antigua & Barbuda|Antigua y Barbuda
AUS|Australia|Australia
AUT|Austria|Austria
AZE|Azerbaijan|Azerbaiyán
BDI|Burundi|Burundi
BEL|Belgium|Bélgica
BEN|Benin|Benín
BES|Caribbean Netherlands|Caribe neerlandés
BFA|Burkina Faso|Burkina Faso
BGD|Bangladesh|Bangladés
BGR|Bulgaria|Bulgaria
BHR|Bahrain|Baréin
BHS|Bahamas|Bahamas
BIH|Bosnia & Herzegovina|Bosnia y Herzegovina
BLM|St. Barthélemy|San Bartolomé
BLR|Belarus|Bielorrusia
BLZ|Belize|Belice
BMU|Bermuda|Bermudas
BOL|Bolivia|Bolivia
BRA|Brazil|Brasil
BRB|Barbados|Barbados
BRN|Brunei|Brunéi
BTN|Bhutan|Bután
BVT|Bouvet Island|Isla Bouvet
BWA|Botswana|Botsuana
CAF|Central African Republic|República Centroafricana
CAN|Canada|Canadá
CCK|Cocos (Keeling) Islands|Islas Cocos
CHE|Switzerland|Suiza
CHL|Chile|Chile
CHN|China|China
CIV|Côte d’Ivoire|Côte d’Ivoire
CMR|Cameroon|Camerún
COD|Congo - Kinshasa|República Democrática del Congo
COG|Congo - Brazzaville|Congo
COK|Cook Islands|Islas Cook
COL|Colombia|Colombia
COM|Comoros|Comoras
CPT|Clipperton Island|Isla Clipperton
CPV|Cape Verde|Cabo Verde
CRI|Costa Rica|Costa Rica
CUB|Cuba|Cuba
CUW|Curaçao|Curazao
CXR|Christmas Island|Isla de Navidad
CYM|Cayman Islands|Islas Caimán
CYP|Cyprus|Chipre
CZE|Czechia|Chequia
DEU|Germany|Alemania
DGA|Diego Garcia|Diego García
DJI|Djibouti|Yibuti
DMA|Dominica|Dominica
DNK|Denmark|Dinamarca
DOM|Dominican Republic|República Dominicana
DZA|Algeria|Argelia
ECU|Ecuador|Ecuador
EGY|Egypt|Egipto
ERI|Eritrea|Eritrea
ESH|Western Sahara|Sáhara Occidental
ESP|Spain|España
EST|Estonia|Estonia
ETH|Ethiopia|Etiopía
FIN|Finland|Finlandia
FJI|Fiji|Fiyi
FLK|Falkland Islands|Islas Malvinas
FRA|France|Francia
FRO|Faroe Islands|Islas Feroe
FSM|Micronesia|Micronesia
GAB|Gabon|Gabón
GBR|United Kingdom|Reino Unido
GEO|Georgia|Georgia
GGY|Guernsey|Guernesey
GHA|Ghana|Ghana
GIB|Gibraltar|Gibraltar
GIN|Guinea|Guinea
GLP|Guadeloupe|Guadalupe
GMB|Gambia|Gambia
GNB|Guinea-Bissau|Guinea-Bisáu
GNQ|Equatorial Guinea|Guinea Ecuatorial
GRC|Greece|Grecia
GRD|Grenada|Granada
GRL|Greenland|Groenlandia
GTM|Guatemala|Guatemala
GUF|French Guiana|Guayana Francesa
GUM|Guam|Guam
GUY|Guyana|Guyana
HKG|Hong Kong SAR China|RAE de Hong Kong (China)
HMD|Heard Island & McDonald Islands|Islas Heard y McDonald
HND|Honduras|Honduras
HRV|Croatia|Croacia
HTI|Haiti|Haití
HUN|Hungary|Hungría
IDN|Indonesia|Indonesia
IMN|Isle of Man|Isla de Man
IND|India|India
IOT|British Indian Ocean Territory|Territorio Británico del Océano Índico
IRL|Ireland|Irlanda
IRN|Iran|Irán
IRQ|Iraq|Irak
ISL|Iceland|Islandia
ISR|Israel|Israel
ITA|Italy|Italia
JAM|Jamaica|Jamaica
JEY|Jersey|Jersey
JOR|Jordan|Jordania
JPN|Japan|Japón
KAZ|Kazakhstan|Kazajistán
KEN|Kenya|Kenia
KGZ|Kyrgyzstan|Kirguistán
KHM|Cambodia|Camboya
KIR|Kiribati|Kiribati
KNA|St. Kitts & Nevis|San Cristóbal y Nieves
KOR|South Korea|Corea del Sur
KWT|Kuwait|Kuwait
LAO|Laos|Laos
LBN|Lebanon|Líbano
LBR|Liberia|Liberia
LBY|Libya|Libia
LCA|St. Lucia|Santa Lucía
LIE|Liechtenstein|Liechtenstein
LKA|Sri Lanka|Sri Lanka
LSO|Lesotho|Lesoto
LTU|Lithuania|Lituania
LUX|Luxembourg|Luxemburgo
LVA|Latvia|Letonia
MAC|Macao SAR China|RAE de Macao (China)
MAF|St. Martin|San Martín
MAR|Morocco|Marruecos
MCO|Monaco|Mónaco
MDA|Moldova|Moldavia
MDG|Madagascar|Madagascar
MDV|Maldives|Maldivas
MEX|Mexico|México
MHL|Marshall Islands|Islas Marshall
MKD|North Macedonia|Macedonia del Norte
MLI|Mali|Mali
MLT|Malta|Malta
MMR|Myanmar (Burma)|Myanmar (Birmania)
MNE|Montenegro|Montenegro
MNG|Mongolia|Mongolia
MNP|Northern Mariana Islands|Islas Marianas del Norte
MOZ|Mozambique|Mozambique
MRT|Mauritania|Mauritania
MSR|Montserrat|Montserrat
MTQ|Martinique|Martinica
MUS|Mauritius|Mauricio
MWI|Malawi|Malaui
MYS|Malaysia|Malasia
MYT|Mayotte|Mayotte
NAM|Namibia|Namibia
NCL|New Caledonia|Nueva Caledonia
NER|Niger|Níger
NFK|Norfolk Island|Isla Norfolk
NGA|Nigeria|Nigeria
NIC|Nicaragua|Nicaragua
NIU|Niue|Niue
NLD|Netherlands|Países Bajos
NOR|Norway|Noruega
NPL|Nepal|Nepal
NRU|Nauru|Nauru
NZL|New Zealand|Nueva Zelanda
OMN|Oman|Omán
PAK|Pakistan|Pakistán
PAN|Panama|Panamá
PCN|Pitcairn Islands|Islas Pitcairn
PER|Peru|Perú
PHL|Philippines|Filipinas
PLW|Palau|Palaos
PNG|Papua New Guinea|Papúa Nueva Guinea
POL|Poland|Polonia
PRI|Puerto Rico|Puerto Rico
PRK|North Korea|Corea del Norte
PRT|Portugal|Portugal
PRY|Paraguay|Paraguay
PSE|Palestinian Territories|Territorios Palestinos
PYF|French Polynesia|Polinesia Francesa
QAT|Qatar|Catar
QOO|Outlying Oceania|Territorios alejados de Oceanía
QUU|European Union|Unión Europea
REU|Réunion|Reunión
ROU|Romania|Rumanía
RUS|Russia|Rusia
RWA|Rwanda|Ruanda
SAU|Saudi Arabia|Arabia Saudí
SDN|Sudan|Sudán
SEN|Senegal|Senegal
SGP|Singapore|Singapur
SGS|South Georgia & South Sandwich Islands|Islas Georgia del Sur y Sandwich del Sur
SHN|St. Helena, Ascension & Tristan da Cunha|Santa Elena
SJM|Svalbard & Jan Mayen|Svalbard y Jan Mayen
SLB|Solomon Islands|Islas Salomón
SLE|Sierra Leone|Sierra Leona
SLV|El Salvador|El Salvador
SMR|San Marino|San Marino
SOM|Somalia|Somalia
SPM|St. Pierre & Miquelon|San Pedro y Miquelón
SRB|Serbia|Serbia
SSD|South Sudan|Sudán del Sur
STP|São Tomé & Príncipe|Santo Tomé y Príncipe
SUR|Suriname|Surinam
SVK|Slovakia|Eslovaquia
SVN|Slovenia|Eslovenia
SWE|Sweden|Suecia
SWZ|Eswatini|Esuatini
SXM|Sint Maarten|Sint Maarten
SYC|Seychelles|Seychelles
SYR|Syria|Siria
TAA|Tristan da Cunha|Tristán de Acuña
TCA|Turks & Caicos Islands|Islas Turcas y Caicos
TCD|Chad|Chad
TGO|Togo|Togo
THA|Thailand|Tailandia
TJK|Tajikistan|Tayikistán
TKL|Tokelau|Tokelau
TKM|Turkmenistan|Turkmenistán
TLS|Timor-Leste|Timor-Leste
TON|Tonga|Tonga
TTO|Trinidad & Tobago|Trinidad y Tobago
TUN|Tunisia|Túnez
TUR|Türkiye|Turquía
TUV|Tuvalu|Tuvalu
TWN|Taiwan|Taiwán
TZA|Tanzania|Tanzania
UGA|Uganda|Uganda
UKR|Ukraine|Ucrania
UMI|U.S. Outlying Islands|Islas menores alejadas de EE. UU.
URY|Uruguay|Uruguay
USA|United States|Estados Unidos
UZB|Uzbekistan|Uzbekistán
VAT|Vatican City|Ciudad del Vaticano
VCT|St. Vincent & Grenadines|San Vicente y las Granadinas
VEN|Venezuela|Venezuela
VGB|British Virgin Islands|Islas Vírgenes Británicas
VIR|U.S. Virgin Islands|Islas Vírgenes de EE. UU.
VNM|Vietnam|Vietnam
VUT|Vanuatu|Vanuatu
WLF|Wallis & Futuna|Wallis y Futuna
WSM|Samoa|Samoa
XAA|Pseudo-Accents|Pseudoacentos
XBB|Pseudo-Bidi|Pseudobidi
XKK|Kosovo|Kosovo
YEM|Yemen|Yemen
ZAF|South Africa|Sudáfrica
ZMB|Zambia|Zambia
ZWE|Zimbabwe|Zimbabue
ZZZ|Unknown Region|Región desconocida
""".splitlines())}


def names(iso3, lang='en'):
	"""The names in LANG ('en' or 'es') of the countries of ISO3, the codes of WDPA: several separated by ; for a
	transboundary area ('ESP;FRA', Spain and France). A code that is not in the table is given as it is, never guessed;
	'' without a code."""
	codes = [c.strip() for c in str(iso3 or '').split(';') if c.strip()]
	out = [NAMES[c][lang == 'es'] if c in NAMES else c for c in codes]
	if len(out) < 2:
		return ''.join(out)
	last = out[-1]
	joint = ' and ' if lang != 'es' else ' e ' if last.startswith('I') else ' y '
	return ', '.join(out[:-1]) + joint + last
