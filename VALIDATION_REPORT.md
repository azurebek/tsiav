# TSİAV 2010–2026 validation report

Snapshot: `2026-11-13`

## Audited dataset summary

| Measure | Result |
| --- | --- |
| Core agreement rows | 183 |
| Extended agreement rows | 265 |
| Extended-only rows | 82 |
| Core partner entities | 70 |
| v1.0.1 Candidate publication URLs reviewed | 1165 |
| v1.0.1 Included publication records | 194 |
| v1.0.1 Excluded publication records | 971 |
| v1.0.1 Unresolved publication records | 0 |
| Core official-source references | 254 |
| Unique core official-source URLs | 242 |
| Core rows with signed date | 183 |
| Core rows with approval date | 183 |
| Core rows with date in force | 114 |
| Core framework-title rows | 19 |
| v1.0.1 New-corpus field-audit sample | 30 |

## Automated checks

- PASS — Unique IDs in both release files
- PASS — Identical core and extended schemas
- PASS — Extended release equals core plus extended-only records
- PASS — All core rows are confirmed and marked `core_sample = true`
- PASS — Every released row has an official Resmî Gazete URL
- PASS — Source URL, issue, and publication-date list lengths align
- PASS — All approval dates are present and chronologically valid
- PASS — `is_framework` exactly matches `çerçeve` in the official title
- PASS — Non-military security-force records do not enter the core sample
- PASS — No unresolved split or user-review status remains in the scope exceptions
- PASS — No stale provisional note remains in either release
- PASS — All v1.0.1 publication-level review rows have a final disposition
- PASS — The documented v1.0.1 field-audit sample has no unresolved result

## Known data limitation

- `date_in_force` is supported by evidence for 114 of 183 core rows and 159 of 265 extended rows. A blank records an unverified date. See the coverage audit for the sources and open cases.

## Independent coverage review

See the [review report](docs/independent_coverage_results_uz.md) and [row-level decisions](data/audit/independent_coverage_responses.csv) for the completed review of previously excluded publications.

## v1.0.1 New-corpus field audit

| Measure | Result |
| --- | --- |
| Stratified sample checked | 30 |
| Passed without correction | 27 |
| Corrected during audit | 3 |
| Unresolved audit rows | 0 |

The frozen sample covers approval years, content types, publication channels, instrument levels, and both framework-flag values. Fields were compared with official Resmî Gazete HTML text, official-PDF OCR, or a separately documented official source. Three title defects were corrected; no sampled date, document-number, issue, or source-link error was found. Row-level results are stored in `data/audit/field_audit_v1.csv`.

## v1.0.1 Publication funnel by Resmî Gazete year

| RG year | Index files | Candidates | Included publications | Excluded publications | Audited core source refs |
| --- | --- | --- | --- | --- | --- |
| 2010 | 403 | 98 | 12 | 86 | 7 |
| 2011 | 424 | 94 | 17 | 77 | 32 |
| 2012 | 406 | 91 | 9 | 82 | 11 |
| 2013 | 414 | 84 | 12 | 72 | 17 |
| 2014 | 439 | 92 | 6 | 86 | 9 |
| 2015 | 442 | 87 | 9 | 78 | 11 |
| 2016 | 447 | 130 | 20 | 110 | 24 |
| 2017 | 461 | 113 | 37 | 76 | 47 |
| 2018 | 473 | 90 | 25 | 65 | 38 |
| 2019 | 423 | 31 | 8 | 23 | 8 |
| 2020 | 405 | 52 | 7 | 45 | 8 |
| 2021 | 411 | 48 | 11 | 37 | 12 |
| 2022 | 398 | 53 | 12 | 41 | 16 |
| 2023 | 412 | 31 | 3 | 28 | 5 |
| 2024 | 395 | 26 | 4 | 22 | 5 |
| 2025 | 384 | 25 | 0 | 25 | 1 |
| 2026 | 324 | 20 | 2 | 18 | 3 |

The index, candidate, inclusion and exclusion columns describe the historical v1.0.1 review. The last column counts approval-publication references in the audited dataset. The coverage audit records the additional search and the status of the independent review. The collection snapshot closes on 2026-11-13.

## Core distribution by type

| Type | Rows |
| --- | --- |
| defence_industry | 34 |
| framework | 13 |
| military_financial | 8 |
| other_military | 59 |
| protocol_amendment | 12 |
| training | 57 |

## Core distribution by approval year

| Approval year | Rows |
| --- | --- |
| 2010 | 5 |
| 2011 | 24 |
| 2012 | 9 |
| 2013 | 15 |
| 2014 | 8 |
| 2015 | 7 |
| 2016 | 21 |
| 2017 | 28 |
| 2018 | 27 |
| 2019 | 7 |
| 2020 | 5 |
| 2021 | 8 |
| 2022 | 9 |
| 2023 | 4 |
| 2024 | 3 |
| 2025 | 1 |
| 2026 | 2 |

## Core distribution by publication channel

| Channel | Rows |
| --- | --- |
| both | 71 |
| decision | 105 |
| law | 7 |

## Core distribution by instrument level

| Instrument level | Rows |
| --- | --- |
| inter-agency | 21 |
| intergovernmental | 162 |

## Core partner coverage

| Partner | Rows |
| --- | --- |
| Afghanistan (AFG) | 4 |
| Albania (ALB) | 2 |
| Algeria (DZA) | 2 |
| Azerbaijan (AZE) | 12 |
| Bahrain (BHR) | 2 |
| Bangladesh (BGD) | 1 |
| Benin (BEN) | 1 |
| Brazil (BRA) | 1 |
| Burundi (BDI) | 1 |
| Cameroon (CMR) | 2 |
| Chad (TCD) | 1 |
| Chile (CHL) | 1 |
| Cote d'Ivoire (CIV) | 2 |
| Djibouti (DJI) | 2 |
| Egypt (EGY) | 1 |
| Ethiopia (ETH) | 4 |
| Gabon (GAB) | 2 |
| Gambia (GMB) | 3 |
| Georgia (GEO) | 2 |
| Germany (DEU) | 2 |
| Ghana (GHA) | 1 |
| Guinea (GIN) | 2 |
| Indonesia (IDN) | 1 |
| Iraq (IRQ) | 1 |
| Italy (ITA) | 1 |
| Jordan (JOR) | 4 |
| Kazakhstan (KAZ) | 2 |
| Kosovo (XKX) | 6 |
| Kuwait (KWT) | 1 |
| Kyrgyzstan (KGZ) | 1 |
| Lebanon (LBN) | 3 |
| Libya (LBY) | 3 |
| Madagascar (MDG) | 2 |
| Maldives (MDV) | 1 |
| Mali (MLI) | 2 |
| Mauritania (MRT) | 1 |
| Moldova (MDA) | 1 |
| Mongolia (MNG) | 2 |
| Montenegro (MNE) | 3 |
| Niger (NER) | 3 |
| Nigeria (NGA) | 2 |
| North Macedonia (MKD) | 1 |
| Northern Cyprus (XNC) | 11 |
| Oman (OMN) | 1 |
| Pakistan (PAK) | 10 |
| Poland (POL) | 2 |
| Portugal (PRT) | 1 |
| Qatar (QAT) | 9 |
| Republic of the Congo (COG) | 1 |
| Romania (ROU) | 2 |
| Russia (RUS) | 1 |
| Rwanda (RWA) | 3 |
| Saudi Arabia (SAU) | 6 |
| Senegal (SEN) | 3 |
| Serbia (SRB) | 1 |
| Slovakia (SVK) | 1 |
| Somalia (SOM) | 4 |
| South Korea (KOR) | 5 |
| Spain (ESP) | 2 |
| Sudan (SDN) | 2 |
| Sweden (SWE) | 1 |
| Syria (SYR) | 1 |
| Tanzania (TZA) | 2 |
| Tunisia (TUN) | 1 |
| Uganda (UGA) | 1 |
| Ukraine (UKR) | 1 |
| United Arab Emirates (ARE) | 1 |
| United Kingdom (GBR) | 5 |
| United States (USA) | 10 |
| Uzbekistan (UZB) | 3 |

## Extended-only records

| ID | Partner | Actor type | Recognition | Instrument level |
| --- | --- | --- | --- | --- |
| GRP-1506a39d69e2 | Northern Cyprus (XNC) | coast_guard | limited | inter-agency |
| GRP-84746d22cb03 | Pakistan (PAK) | police | un_member | inter-agency |
| GRP-cec2d7726369 | Ukraine (UKR) | police | un_member | intergovernmental |
| GRP-9e7211eb9577 | Spain (ESP) | gendarmerie | un_member | inter-agency |
| GRP-4dd1312abfda | Mongolia (MNG) | police | un_member | intergovernmental |
| GRP-ccc4f9aafa72 | Afghanistan (AFG) | police | un_member | intergovernmental |
| GRP-cb771ab3a050 | Russia (RUS) | police | un_member | inter-agency |
| GRP-c391aa448818 | Iran (IRN) | police | un_member | intergovernmental |
| GRP-83bfe5161f51 | Russia (RUS) | police | un_member | inter-agency |
| GRP-f1668695fbde | Syria (SYR) | police | un_member | inter-agency |
| GRP-04db33826847 | Syria (SYR) | police | un_member | inter-agency |
| GRP-5fd4f6485ba2 | Georgia (GEO) | police | un_member | intergovernmental |
| GRP-19756126bb66 | Kyrgyzstan (KGZ) | police | un_member | intergovernmental |
| GRP-0dc3766a9be2 | Libya (LBY) | police | un_member | intergovernmental |
| GRP-27bc24f98f6c | Moldova (MDA) | police | un_member | intergovernmental |
| GRP-ce59077de040 | Serbia (SRB) | police | un_member | intergovernmental |
| GRP-cc42992df545 | Mauritania (MRT) | police | un_member | intergovernmental |
| GRP-2792a65663bb | Kyrgyzstan (KGZ) | police | un_member | intergovernmental |
| GRP-6fb8759482f5 | Pakistan (PAK) | police | un_member | intergovernmental |
| GRP-f31b231a8fc4 | South Korea (KOR) | police | un_member | inter-agency |
| GRP-7950fdc658b5 | Tunisia (TUN) | police | un_member | intergovernmental |
| GRP-c29c3e8448ae | Djibouti (DJI) | police | un_member | intergovernmental |
| GRP-6df34f53fff1 | Turkmenistan (TKM) | police | un_member | intergovernmental |
| GRP-943661fc6265 | Gambia (GMB) | police | un_member | intergovernmental |
| GRP-f1db6dc14579 | Azerbaijan (AZE) | police | un_member | intergovernmental |
| GRP-e49dfa2a3c41 | Niger (NER) | police | un_member | intergovernmental |
| GRP-efbdf340ed66 | Azerbaijan (AZE) | police | un_member | inter-agency |
| GRP-89c94b05e7e9 | Qatar (QAT) | police | un_member | intergovernmental |
| GRP-954be022c78f | Tanzania (TZA) | police | un_member | intergovernmental |
| GRP-ffeb29e49325 | Qatar (QAT) | gendarmerie | un_member | intergovernmental |
| GRP-3310b2b813dd | Mexico (MEX) | police | un_member | intergovernmental |
| GRP-1fb1b03c18fa | Azerbaijan (AZE) | police | un_member | intergovernmental |
| GRP-a97fdc145f12 | Guinea-Bissau (GNB) | police | un_member | intergovernmental |
| GRP-86efa6747a5c | Uganda (UGA) | police | un_member | intergovernmental |
| GRP-569e789556a3 | Gabon (GAB) | police | un_member | intergovernmental |
| GRP-d15ceecae22a | Kenya (KEN) | police | un_member | intergovernmental |
| GRP-1caba78b50ce | Gambia (GMB) | police | un_member | intergovernmental |
| GRP-c7d8f0c558c6 | Democratic Republic of the Congo (COD) | police | un_member | intergovernmental |
| GRP-04fcf82515f7 | Somalia (SOM) | police | un_member | intergovernmental |
| GRP-501d100d63c9 | Sweden (SWE) | police | un_member | intergovernmental |
| GRP-d9175faae25a | Djibouti (DJI) | police | un_member | intergovernmental |
| GRP-9fa551674e2b | Cote d'Ivoire (CIV) | police | un_member | intergovernmental |
| GRP-e94f9f5c9141 | Italy (ITA) | police | un_member | intergovernmental |
| GRP-0650f835a10f | Albania (ALB) | police | un_member | intergovernmental |
| GRP-0d3c91c2234f | Northern Cyprus (XNC) | police | limited | intergovernmental |
| GRP-324cdcf5fe44 | Niger (NER) | police | un_member | intergovernmental |
| GRP-139d58c1c293 | France (FRA) | police | un_member | intergovernmental |
| GRP-24d41909fae0 | Somalia (SOM) | police | un_member | intergovernmental |
| GRP-5b5c0de26379 | Tunisia (TUN) | gendarmerie | un_member | intergovernmental |
| GRP-30be47b0ebb4 | Djibouti (DJI) | gendarmerie | un_member | intergovernmental |
| GRP-fb8da22f9a09 | Afghanistan (AFG) | police | un_member | intergovernmental |
| GRP-30fdca6fb523 | Mongolia (MNG) | police | un_member | intergovernmental |
| GRP-258417d21876 | Ghana (GHA) | police | un_member | intergovernmental |
| GRP-b0cd73ba4a5a | Tunisia (TUN) | police | un_member | intergovernmental |
| GRP-8ff9ce8fed42 | Republic of the Congo (COG) | police | un_member | intergovernmental |
| GRP-b09fe5c7472d | Mongolia (MNG) | gendarmerie | un_member | intergovernmental |
| GRP-43f01471d38b | Hungary (HUN) | police | un_member | intergovernmental |
| GRP-f741a9e8e918 | Maldives (MDV) | police | un_member | intergovernmental |
| GRP-cf9b5254f2ca | Kazakhstan (KAZ) | gendarmerie | un_member | intergovernmental |
| GRP-c0db23c622b6 | Northern Cyprus (XNC) | coast_guard | limited | intergovernmental |
| GRP-c966f68182f8 | Somalia (SOM) | police | un_member | intergovernmental |
| GRP-f447ca6fe154 | Northern Cyprus (XNC) | police | limited | intergovernmental |
| GRP-fa01ea5ca149 | Palestine (PSE) | police | limited | intergovernmental |
| GRP-afda4d815019 | Bosnia and Herzegovina (BIH) | police | un_member | intergovernmental |
| GRP-7f68011a788c | Qatar (QAT) | police | un_member | intergovernmental |
| GRP-4719a4ff53e4 | Uzbekistan (UZB) | gendarmerie | un_member | intergovernmental |
| GRP-931a70e3e630 | Rwanda (RWA) | police | un_member | intergovernmental |
| GRP-fb685483f91e | Qatar (QAT) | police | un_member | intergovernmental |
| GRP-5caac36a8ffb | Serbia (SRB) | police | un_member | intergovernmental |
| GRP-a1f9fb8c87b3 | Serbia (SRB) | police | un_member | intergovernmental |
| GRP-9ee58dc8f11f | Ecuador (ECU) | police | un_member | inter-agency |
| GRP-c364a727fcec | Venezuela (VEN) | police | un_member | intergovernmental |
| GRP-8b45ba49d7a9 | Algeria (DZA) | police | un_member | intergovernmental |
| GRP-52261a4060b6 | Uzbekistan (UZB) | police | un_member | intergovernmental |
| GRP-88d7a844bb04 | Uzbekistan (UZB) | police | un_member | intergovernmental |
| GRP-4283373ed4d3 | Palestine (PSE) | police | limited | intergovernmental |
| GRP-740bc544719b | Zambia (ZMB) | police | un_member | intergovernmental |
| GRP-6d5b76858ec0 | Uzbekistan (UZB) | police | un_member | intergovernmental |
| GRP-767180aaabf4 | Uzbekistan (UZB) | police | un_member | intergovernmental |
| GRP-9e9306ab67f6 | Zambia (ZMB) | police | un_member | intergovernmental |
| GRP-b2e893a68199 | Kazakhstan (KAZ) | police | un_member | intergovernmental |
| GRP-bceb293d4f70 | Mexico (MEX) | police | un_member | intergovernmental |

## Scope-exception disposition

| Scope status | Rows |
| --- | --- |
| auto_exclude | 7 |
| context_only | 5 |
| extended_only | 82 |

The report is generated by `scripts/14_build_validation_report.py`; manual edits to this file will be overwritten.
