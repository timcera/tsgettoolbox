## v27.2.0 (2027-01-01)

### Feat

- updated utils.read_netrc to support tsgettoolbox_ncei plus several changes to make it more robust
- added optional keyword to allow for a user to accept download limits if an API key isn't strictly required

### Fix

- tolerate incomplete optional netrc entries (#47)
- removed deprecated USGS NWIS service from tests

## v27.1.1 (2026-11-10)

### Fix

- removed unused dependencies that are now part of plugins, use "cli_decorator" exclusively, clean up

## v27.1.0 (2026-10-14)

### Feat

- finished all plugin style architecture

## v27.0.0 (2026-10-10)

### BREAKING CHANGE

- the plugin architecture needs to advance in one step

### Refactor

- started development of plugin system to have the smallest number of dependencies

## v26.4.0 (2026-10-07)

### Feat

- added NLDAS3, re-worked wdfn_ to return proper numeric types as needed, updates wdfn *.json files

## v26.3.2 (2026-09-29)

### Fix

- added wdfn_read_normal_observations and wdfn_read_interval_observations to top level import

## v26.3.1 (2026-09-26)

### Fix

- added docs for wdfn_*, clarified different processing for ts and info tables, added processing of ".." in "time" keyword

## v26.2.7 (2026-06-24)

### Fix

- needed to remove tests from sdist because of pypi size limits
- needed to remove tests from sdist because of pypi size limits

## v26.3.0 (2026-09-25)

### Feat

- add all 'wdfn_*' function to support new USGS web services

### Fix

- fixed bug on 1.5 version of pandas that affected "wdfn_read_interval_observations" and "wdfn_read_normal_observations"
- account for different json_normalize behavior across different pandas versions
- used "deprecated" package to support python < 3.13

### Refactor

- sort imports, minor refactors, removed terraclimate2C and terraclimate4C
## v26.2.7 (2026-06-24)

### Fix

- needed to remove tests from sdist because of pypi size limits

## v26.2.6 (2026-06-24)

### Fix

- add new location for functions so that functions are also at top level, use pydantic for validation

## v26.2.5 (2026-06-11)

### Fix

- update toolbox_utils to support numpy 1.*

## v26.2.4 (2026-06-11)

## v26.2.3 (2026-05-29)

## v26.2.2 (2026-03-13)

### Fix

- fixes for various pandas deprecations

## v26.2.1 (2026-02-21)

## v26.2.0 (2026-02-21)

### Feat

- add variables to ldas_* available from Giovanni and cleanups

## v26.1.1 (2026-01-11)

### Fix

- correct nwis defaults for outputDataTypeCd, seriesCatalogOutput, and siteOutput

## v26.1.0 (2025-11-18)

### Feat

- add NLDAS VIC model
- add NLDAS VIC model
- add NLDAS VIC model

### Fix

- returned to using a built-in daymet downloader instead of pydaymet because pydaymet is broken

## v26.0.1 (2025-11-04)

## v26.0.0 (2025-11-01)

### BREAKING CHANGE

- with the parameter name change old ldas scripts won't work

### Fix

- ldas parameter names have changed in the move to giovanni
- for some reason "cz bump" didn't update the VERSION file with the new version

### Refactor

- sourcery refactor
- remove unused file.csv

## v25.2.2 (2025-06-12)

### Fix

- update to the latest names for all the ldas download URLs
- several small fixes

## v25.2.1 (2025-04-28)

## v25.2.0 (2025-04-28)

### Feat

- removed USGS THREDDS support since that service was removed

## v25.1.12 (2024-11-25)

### Fix

- eliminate distutils
- remove deprecated distutils

## v25.1.11 (2024-07-04)

## v25.1.10 (2024-03-31)

### Fix

- misc fixes

## v25.1.9 (2023-12-16)

### Refactor

- refactors
- refactor and misc

## v25.1.8 (2023-07-27)

## v25.1.7 (2023-07-25)

## v25.1.6 (2023-06-08)

### Fix

- **nwis_iv**: corrected tz_locallize to handle DST transitions
- isolated cltoolbox.command calls to only register command line functions when run from the command line and not when imported

### Perf

- **nwis.py**: removed unneeeded code that read the pmcodes file, but then did nothing and refactor names to be clearer

## v25.1.5 (2023-02-14)

## v25.1.4 (2023-02-14)

### Refactor

- removed unnecessary imports, reformatted docstrings

## v25.1.3 (2023-02-05)

## v25.1.2 (2023-01-16)

## v25.1.1 (2023-01-08)

## v25.1.0 (2023-01-07)

### Feat

- brought cdo_api_py into the codebase since original author wasn't updating

### Fix

- fixed internal imports

### Refactor

- removed .gitmodules because no longer need ish_parser
- **ish_parser**: wrote my own ish_parser in ncei_ish and this directory was just hanging on

## v25.0.1 (2022-10-16)

### Fix

- going back to pydap even though doesn't support 3.10
- removed walrus operator to run on 3.7 and added xarry[io] so 3.10 doesn't try to use pydap

## v25.0.0 (2022-10-13)

### Fix

- general fixes to support toolbox_utils >= 1.0.0 and < 2.0.0

## v24.0.2 (2022-09-29)

### Fix

- Fix a bug in the ldas function

## v24.0.1 (2022-09-29)

### Refactor

- improvement of pyproject.toml
- move to toolbox_utils.tsutils and complete pyproject.toml

## v24.0.0 (2022-08-25)

### Refactor

- moved tsutils to toolbox_utils

## v23.27.1 (2022-08-21)

### Refactor

- replaced mando with cltoolbox

## v23.27.0 (2022-07-06)

### Feat

- **hydstra**: thanks to Tom Jobes who added support for the hydstra web services

## v23.26.7 (2022-06-22)

### Fix

- **coops**: fixed datetime index

## v23.26.6 (2022-06-22)

### Fix

- **ldas**: fixed all the variables in the ldas suite to allow missing startDate and endDate

## v23.26.5 (2022-06-21)

### Fix

- **ldas**: fixed if endDate is None

## v23.26.4 (2022-06-21)

### Fix

- **ldas**: fixed default startDate and endDate if None

## v23.26.3 (2022-06-20)

### Fix

- **ndbc**: ndbc now handles empty gzip files

## v23.26.2 (2022-06-14)

### Fix

- **daymet**: corrected the measureParams when set to "all"

## v23.26.1 (2022-05-30)

### Fix

- **modis**: fixed modis docstring, cli help, api help

## v23.26.0 (2022-05-30)

### Feat

- **ldas**: changed black to not process ldas so that ldas docstrings work

### Fix

- **ldas**: fixed the ldas docstrings to support command line and Python api help

## v23.25.0 (2022-05-27)

### Feat

- for all functions based on requests shifted to async_retriever

## v23.24.0 (2022-05-05)

### Feat

- split ldas into separate functions

## v23.23.0 (2022-04-23)

### Feat

- **ncei**: added internal parser for ish

### Perf

- **coops**: better handling of begin_date and end_date now constrained to station period of record

## v23.22.2 (2022-03-26)

### Fix

- **twc.py**: removed debugging print statements
- **ncei.py**: corrected factor for ncei_ghcnd_ftp
- **cdec.py**: fixed filtering of station parameters
- **opendap**: fixed and improved speed for all pydap downloads

## v23.22.1 (2022-02-14)

## v23.22.0 (2022-02-14)

### Feat

- **docstrings**: use new dostring template format in latest tstoolbox

## v23.21.3 (2022-02-07)

### Fix

- misc fixes

## v23.21.2 (2021-12-16)

## v23.21.1 (2021-12-16)

## v23.21.0 (2021-12-15)

### Fix

- misc
- pip_requirements.txt to reduce vulnerabilities

### Feat

- added rivergages and swtwc from the USACE

## v23.20.1 (2021-11-24)

### Fix

- misc import fixes and removal of zeep and tables dependencies
- minor edits while going through code to make sure "tables" package isn't used
- **usgs_eddn**: removed usgs_eddn since no longer available
- **nwis_gwlevels**: unstacked on "site_no" and no longer set time zone name in "Datetime" title

## v23.20.0 (2021-11-22)

### Feat

- added ncei_ish and improved ncei download using the cdo-api-py library

## v23.19.0 (2021-11-15)

### Feat

- **ncei**: parallelized downloads for all NCEI CDO sources
- replaced xarray/pydap with siphon and made opendap downloads multi-threaded
- **metdata**: added many new observation datasets by using thredds.northwestknowledge.net instead of usgs cida

## v23.18.1 (2021-10-05)

### Fix

- **epa_wqp**: countycode and statecode included in epa_wqp function

## vv23.18.0 (2021-09-07)

### Fix

- reset version number in pyproject.toml so the 'cz bump' would work correctly

## v23.16.1 (2021-09-07)

### Fix

- reset version numbers so 'cz bump' works

## v23.16.0 (2021-09-07)

### Fix

- **MANIFEST.in**: added correct path to include pmcodes.dat which is required by nwis_* subcommands

## vusgs_flet (2021-08-21)

### Feat

- **usgs_flet.py**: renamed usgs_whets and split into usgs_flet_stns and usgs_flet_narr

## v23.15.8 (2021-08-01)

## v23.15.7 (2021-07-25)

## v23.15.6 (2021-07-24)

## v23.14.6 (2021-07-22)

### Fix

- netcdf4 dep., docs

## v23.13.6 (2021-07-07)

### Fix

- Finished some part of terraclimate
fix: rename ncdc to ncei
fix: ldas deprecated "variable" in favor of "variables"
fix: ncei 1/10 degC to full degC
fix: ncei allow for prefix or no prefix for variables
fix: ncei add units to column header.
docs: misc.

### Refactor

- Apply all tests in .pre-commmit-config.yaml
feat: Add metdata.

## v23.11.5 (2021-06-10)

### Fix

- various small fixes.

## v23.10.5 (2021-05-19)

### Feat

- Added usgs_whets pull from USGS-CIDA
fix: Minor fixes for ncei and fawn

## v22.10.5 (2021-05-14)

### Fix

- The rolling download feature of ncdc/ncei now works correctly.
refactor: Renamed all "ncdc" to "ncei" to match name change from
National Climatic Data Center, to National Centers for Environmental
Information.
docs: Small fixes for the ncdc -> ncei name change
style: Removed all trailing spaces and used "black" to reformat.

## v22.9.4 (2021-05-12)

### Fix

- Better defaults in xr.open_dataset
- Made metdata variables a keyword.

## v22.8.4 (2021-05-07)

### Feat

- Added metdata download.

## v21.8.4 (2021-03-14)

### Fix

- Now will co

## v21.7.4 (2021-03-06)

### Feat

- Allow for multiple variables in ldas.

## v21.6.4 (2021-03-06)

### Fix

- Make Literal work with Python 3.6.7.

## v21.5.4 (2021-03-06)

### Fix

- Requests now retries. Better docs. typic.al
- Removing remnants of "odo".

### Perf

- Removed dependence on "odo".

## v21.4.4 (2021-02-11)

### Fix

- fawn-handled empty responses.

## v21.3.4 (2021-02-11)

### Fix

- Fixed start and end dates in fawn.
- Testing of station names was incorrect.

## v21.2.3 (2021-02-01)

### Fix

- Spelling errors/mechanize is new dependency

### Feat

- Added FAWN support.

## v21.1.2 (2020-09-05)

### Fix

- Bunch of miscellaneous fixes.
- Added units to column names for cpc.
- Updated to latest URL for cdec
- COOPS now uses https.

## v21.1.1 (2020-04-30)

## v20.42.11.23 (2020-03-28)

## v20.42.11.22 (2020-03-09)

## v20.42.11.21 (2020-03-09)

## v20.41.11.21 (2019-11-20)

## v18.39.11.21 (2019-11-02)

## v17.38.11.21 (2019-10-21)

## v17.38.11.20 (2019-10-03)

## v17.38.11.18 (2019-09-18)
