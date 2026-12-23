# Local evidence and exact tables

The running app reads local snapshots. Refresh them from the source material and rerun the regression tests before publishing updates.

| File | Source and preparation |
| --- | --- |
| [CDO 2024 population CSV](cdo_population_2024.csv) | Transcribed from the [PSA PSGC city table](https://psa.gov.ph/classification/psgc/barangays/1030500000), which publishes the 2024 Census of Population counts. The 80 rows have unique barangay codes and sum to the official city total of 741,617. The [Region X Table C workbook](https://psa.gov.ph/system/files/phcd/Region%20X_0.xlsx) returned HTTP 403 from this environment, so the import uses PSA’s published city table. |
| [Indicator tables](indicators.json) | City population and GDP figures from PSA. CDO annual permit totals and accommodation and food service permits from [CLUP Table 145](https://www.cagayandeoro.gov.ph/phocadownloadpap/CDO%20CLUP%202024-2032%20-%20Volume%203%20PART%202.pdf#page=30), PDF pages 30 and 32. Regional formal-sector establishments, employment, and revenue from [PSA ASPBI Table 1](https://rsso10.psa.gov.ph/content/2024-annual-survey-philippine-business-and-industry-accommodation-and-food-service). |
| [PDF passages](passages.json) and [source manifest](sources.json) | Selected passages adapted from official PDFs. Each passage identifies the publisher, period, original PDF page, and table or figure when available. The snapshots keep the official page links without requiring live PDF downloads during chat. |
| [CDO menu observations](cdo_menu_observations.csv) | The app loads 229 dated item rows grouped into 62 listings by venue and source URL. The snapshot covers 13 named barangays and earlier city-only observations, with review dates from December 9 to 22, 2026. Blank barangay means the earlier sample recorded only CDO. `platform_reviews` is the review count or lower-bound label displayed on the menu platform when available. It repeats per branch and should never be summed across item rows. Compare menus using distinct branches. The original [JSON sample](competitors.json) is a baseline snapshot. |

The 2018–2022 CDO permit counts, the 2023 regional Listing of Establishments distribution, and the 2022/2024 formal-sector regional ASPBI totals have different definitions. Their values do not form a single time series.

The CSV is the runtime menu sample. The legacy JSON is retained for comparison. The competitor scan checks eligible listings for direct and related terms and shows up to six matches. The optional menu category tool counts each eligible listing once per matching category.

The [October 2026 PSA consumer price release](https://rsso10.psa.gov.ph/special-release/node/1684058561) adds three published observations for CDO food, restaurant and accommodation, rice, and vegetable inflation. These are year-on-year rates for all income households from Tables B and C.

The PDF corpus contains 39 page-specific passages. The CDO Citizen Charter adds a business licensing passage. The city plan covers public markets, licensing, site access, utilities, local crops, fisheries, and supply routes. PSA PDFs cover census growth, business registrations, establishment size, consumer prices, and tourism. The DTI Negosyo Center guide covers how to find business support, mentoring, and trade assistance. Retrieval returns at most two passages with page links. Exact comparisons use the structured tables.
