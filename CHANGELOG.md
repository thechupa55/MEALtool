# Changelog

All notable changes to this project are documented in this file.

## [Unreleased]

### Added
- Added project `ECHO` with partner `Slavic Heart (ECHO)` and renamed Nansen partner to `Slavic Heart (Nansen)`.
- Added indicator `activities_cfs_mobile_children` (`children only`, same threshold logic as activities KPI but without adults).
- Added `type_3` disaggregation mode for `ECHO` in `Indicator Monthly`.
- Added `type_3` rendering in `Indicator Monthly` with fixed hierarchy:
  - `Female/Male` -> 4 age groups -> `Local/IDP/Returnee` x `Without/With disability`
  - horizontal row totals and vertical bottom total row.
- Added child-profile enrichment for `type_3` by `Child ID`:
  - `Age Current`, `Status IDP`, `Disability status`.
- Added adult-profile enrichment for `type_3` by `Adult ID`:
  - `Age`, `Displacement status`;
  - if adult disability column is absent, fallback to `Without disability`.
- Added reference tables for:
  - project defaults (`PROJECT_INDICATOR_PRESETS`)
  - partner overrides (`PROJECT_PARTNER_INDICATOR_PRESETS`).
- Added new `Indicators List` tab with project-wise indicator registry:
  - grouped by project
  - each indicator includes a plain-language counting logic note.
- Added mandatory project context selection before analysis:
  - `Project -> Partner` hierarchy in sidebar.
  - Supported contexts:
    - `Nansen 2026`: `Direct`, `Istok`, `R2F`, `LMW`, `Slavic Heart (Nansen)`, `Posmishka`.
    - `ECHO`: `Slavic Heart (ECHO)`.
    - `DoS`: `Direct`, `VoR`, `RC`.
- Added project-level indicator presets in config to drive context-aware KPI calculation on the `Indicators` tab.
- Added project+partner indicator presets:
  - `ECHO / Slavic Heart (ECHO)` uses dedicated KPI set:
    - `# of children participating in recreational CP activities and other group activities (all registered to CP/MHPSS activities)`
    - `# of children and adults who received mental health and/or psychosocial support (MHPSS)`
    - `# of individuals who attended Safe Families positive parenting group or children’s sessions`
- Added reusable `attendance_unique_participants_core(...)` helper for Attendance List unique-ID KPI counting with optional site/program filters.
- Added `Context` sheet to exported Excel report with selected `Project` and `Partner`.
- Started on 2026-03-03: implementation of a dedicated `Activities` tab for activity display and counting.
- Added separate `P01 DoS` tab with monthly P01 table from `Attendance List`.
- Added P01 metric banner in `Indicators`:
  - `P01: Number of individual beneficiaries participating in Child Protection Services`.
- Added P01 as item `4)` in `Indicator Monthly` by duplicating the P01 monthly table output.
- Added `Indicator Monthly` tab (right after `Indicators`) with monthly breakdown tables for all 3 headline indicators.
- Added `Activities` tab based on `Attendance List` sheet with strict Child-ID counting for:
  - `Recreational activities (static)` (`program = recreational_activity` + `Mobile or CFS = CFS`)
  - `Recreational activities (mobile)` (`program = recreational_activity` + `Mobile or CFS = Mobile`)
  - `Provision of Explosive Ordnance Risk Education (EORE)` (`program = EORE`)
  - output columns: `girl`, `boy`, `female`, `male`, `Total`.
  - added monthly breakdown by `Date of attendance` with the same gender/total columns.
- Added transposed monthly layout in `Indicator Monthly`:
  - rows: `# of girls`, `# of boys`, `# of women`, `# of men`, `total`
  - month columns + `Overall` summary column.
- Added third sidebar sheet selector `Attendance sheet` with default `Attendance List`.
- Extended child CP services programs in CP indicator logic and UI:
  - added `SEL`, `SOCR`, `GBV`, `LA`
  - kept `EORE` and updated expected column order.
- Added adult CP third program mapping:
  - `Adult Youth Resilience sessions column`.
- Added robust file-switch state reset for mapping keys to avoid stale mappings after switching between different Excel files.
- Added deterministic date parsing order in `parse_mixed_date` (`utils.py`) before generic fallback.
- Added reproducible dependency lockfile:
  - `requirements.lock`
  - README section for lockfile setup.
- Added lint/typecheck commands to README and added tools to dependencies:
  - `ruff`
  - `mypy`.
- Added P01 logic hint in `P01 DoS` tab and documented the same rule in `README.md`.
- Added a unified `Reference` block/tab that combines:
  - project indicator registry (former `Indicators List`),
  - disaggregation registry by project (former `Disaggregation type`),
  - practical examples for both `type_1 (Nansen)` and full `type_2 (DoS)` layouts.

### Changed
- Changed project disaggregation registry:
  - `ECHO` now uses `type_3`.
- Changed `Reference` examples:
  - added full `type_3` example reflecting fixed hierarchy and totals.
- Reworked `Indicator Monthly` tab:
  - now renders only indicators active for selected project/partner context
  - each indicator is shown as a matrix:
    - rows: `girls`, `boys`, `women`, `men`, `Total`
    - columns: months + `Total`.
  - totals are now aligned with `Indicators` tab by using a shared indicator total computation cache.
- Consolidated indicator total calculations into one shared function (`_compute_indicator_total`) used by both:
  - `Indicators` (banner totals),
  - `Indicator Monthly` (total row alignment).
- Changed `Nansen 2026` indicator preset scope from partner-specific to project-wide:
  - the same 4 project indicators now apply to all Nansen partners (including `Direct`).
- Changed logic for KPI `# of children/adults attending CFSs and Mobile activities`:
  - source: `Attendance List`
  - qualification: `Child ID` with at least 2 visits in any program (`Program` non-empty)
  - visit identity: `Attendance ID` (same `Date of attendence` can contain multiple visits if `Attendance ID` differs).
  - expanded to include `Adult Attendance list` with the same rule:
    - source columns: `Adult ID`, `Program name`, `Date of attendence`, `Attendance ID`
    - qualification: at least 2 visits in any non-empty program, counted by unique `Attendance ID`.
- Changed logic for KPI `# of children and adults who received mental health and/or psychosocial support (MHPSS)`:
  - source: `Attendance List` (`Program`, `Date of attendence`, `Attendance ID`)
  - eligible programs only: `TEAM_UP`, `HEART`, `CYR`, `ISMF`
  - thresholds: `TEAM_UP >= 12` visits, `HEART >= 10`, `CYR >= 10`, `ISMF >= 10`
  - participant counted once even if multiple programs are completed
  - achievement month is the month of first completed eligible program.
- Changed logic for KPI `# of individuals who attended Safe Families positive parenting group or children’s sessions`:
  - source: both `Attendance List` (children) and `Adult Attendance list` (adults)
  - children programs: `safe_families`, `safe families`, `jswp`
  - adult programs: `safe_families`, `safe families`
  - counting rule:
    - children: at least `5` sessions in allowed child programs
    - adults: at least `5` sessions in allowed adult programs
    - sessions counted by unique `Attendance ID` per participant.
- Changed logic for KPI `# of children who received Early Childhood Education (ECE) in DLCs or mobile locations`:
  - source: `Attendance List`
  - eligible program: `ECE` (name variants supported)
  - threshold: at least `5` sessions by unique `Attendance ID`
  - supporting fields: `Program`, `Attendance ID`, `Date of attendence`
  - `5` is currently a design-stage parameter and is intentionally configurable.
- Added config constant `ECE_MIN_SESSIONS_THRESHOLD` with inline note that this value is expected to change.
- Updated app title from `MEAL Counter Tool v1` to `MEAL Counter Tool v2`.
- Changed P01 logic to cascade mode:
  - choose the earliest qualifying date between:
    - condition A (`EORE >= 1`, first EORE date),
    - condition B (`>=2` visits in CP programs, second-visit date).
- Renamed tabs for clearer navigation:
  - `CP Services Indicator` -> `CP Services`
  - `Structured` -> `structured MHPSS programs`
  - `Safe Families Monthly` -> `Safe Families`
- Updated P01 table display to split by sex into subtabs:
  - `Female`
  - `Male`.
- Reordered tabs so `Activities` is directly after `Data Quality`.
- Standardized many column selectors to `pick_col_with_default(...)` and unified empty-selection policy.
- Improved fallback behavior: if default column is not found, selectors now use explicit empty option instead of silently picking first column.
- Changed adult Youth Resilience default mapping target to `Unstructured MHPSS Activities Youth Resilience` (with fallback compatibility).
- Reworded structured indicator labels to reflect current implemented scope (children).
- Moved `Reference` to the last position in the main tab order.
- Changed DoS monthly rendering in `Indicator Monthly` so it uses DoS-style disaggregation (`type_2`) and removed dependency on a standalone `P01 DoS` tab.
- Removed user-facing disaggregation override from sidebar settings and switched to project-driven reference/config behavior.

### Fixed
- Fixed false mapping resets on theme switch by using content-based file signature (`len + md5`) instead of including filename.
- Fixed duplicate Streamlit widget keys by separating `Activities` and `P01 DoS` mapping keys (`act_*` vs `p01_*`).
- Fixed Streamlit session-state warning in structured tab caused by selectbox `index` + explicit state assignment conflict.
- Fixed adults not appearing in CP monthly totals in `Indicator Monthly` by including unknown-gender counts in `total`.
- Fixed repeated heavy calculations across tabs by introducing per-rerun memoization wrappers in `app.py`.
- Fixed potential crashes when mapped columns are empty/unavailable by adding safe column accessors in `core.py`.
- Removed pollution of source dataframes by no longer adding `EMPTY_COL_OPTION` as a physical column.
- Fixed adult attendance date auto-mapping regression that produced `Unknown` month buckets:
  - adult date aliases now prioritize `Date` before `Date attendence`/`Date attendance` variants,
  - added parseable-date fallback so stale session mapping is auto-corrected to a valid date column.

### Quality
- Added dependency upper bounds in `requirements.txt`.
- Improved local quality workflow with `pytest`, `ruff`, and `mypy` execution paths documented in README.
- Added typing support for pandas in the local toolchain (`pandas-stubs`) and aligned type annotations so `mypy` passes on `app.py`, `core.py`, `utils.py`, and `config.py`.

## [1.3.0] - 2026-02-25

### Added
- Added `Data Quality` tab with targeted checks:
  - Parent name with multiple phones (`Full Parent Name -> many Parents phone`)
  - Child name duplicates (`Child Full Name`) with details:
    - `Settlement`
    - `Full Parent Name`
    - `Parents phone`
    - `Date of birth`
  - Phone used by multiple parent names (`Parents phone -> many Full Parent Name`)
  - CSV exports for all data-quality checks.
- Added `Status IDP` tab:
  - Based on `Status IDP` values (`local`, `idp`, `returnee`)
  - Gender split with `girl`, `boy`, `unknown`, `Total`
  - Uses CP-indicator filter (`>=2 sessions`) for child records.

### Changed
- Reordered main tabs to:
  - `Preview`, `Data Quality`, `Indicators`, `CP Services Indicator`, `Structured`, `Structured Monthly`, `Safe Families Monthly`, `Geography`, `Disability`, `Status IDP`, `Downloads`.
- Updated column ordering in multiple tables:
  - Child CP monthly gender: `Month, girl, boy, Total, unknown`
  - Structured monthly by first program + gender: `Month, Program, girl, boy, Total, unknown`
  - Safe Families child monthly gender: `Month, girl, boy, Total, unknown`
  - Disability / Status IDP gender tables: `girl` before `boy`
  - Adult CP monthly gender: `Month, female, male, Total, unknown`
  - Adult Safe Families monthly gender: includes `Total`.
- Added `Total` columns where needed across monthly gender tables (child and adult).

### Fixed
- Restored correct child gender logic (`boy/girl`) in structured monthly tables after intermediate regressions.
- Fixed adult monthly CP gender table to reliably include `Total`.
- Improved column resolution and fallback handling for key list/report outputs.

## [1.2.0] - 2026-02-25

### Added
- Added new `Indicators` tab (after `Preview`) with 3 headline indicators:
  - `# of individuals participating in child protection services`
  - `# of children and adults who received mental health and/or psycosocial support (structured MHPSS programs)`
  - `# of individuals who attended Safe Families positive parenting group or childrens sessions`
- Added highlighted KPI banner component for key indicators (`render_indicator_banner`).

### Changed
- Updated `Structured Monthly` tabs order so `Monthly by first program + gender` is directly after `Monthly by first program`.
- Added robust child name auto-detection with alias support (`Child Full Name` and alternative label variant) and column-letter fallback.
- Updated labels/metrics:
  - `Total child indicator achievements (all time)`
  - `Child Safe Families completed (total)`.

## [1.1.0] - 2026-02-25

### Added
- Added dual-sheet workflow: `Child Info` and `Adult Info` can be loaded simultaneously from one Excel file.
- Added support for optional `Adult ID` in sidebar settings.
- Added adult logic to `CP Services Indicator`:
  - Adult indicator based on `Safe Families + Unstructured MHPSS Activities >= 2 sessions`
  - Adult monthly achievements block with tabs:
    - `Monthly total (Adults)`
    - `Monthly by gender (Adults)`
    - `Adults list`
  - Adult CSV exports for indicator and monthly views.
- Added adult logic to `Safe Families Monthly`:
  - Separate metrics/table/export for adults (`male/female`).

## [1.0.0] - 2026-02-24

### Added
- Core Streamlit app for Child Info with tabs:
  - `Preview`
  - `Structured`
  - `Structured Monthly`
  - `CP Services Indicator`
  - `Safe Families Monthly`
  - `Geography`
  - `Disability`
  - `Downloads`
- Structured first-time monthly reporting with:
  - monthly total
  - by first program
  - by gender
  - child list export
- CP Services indicator core logic (`>=2 total sessions`) and child export list.
- Safe Families monthly by gender (child).
- Geography analysis and Disability analysis tables/exports.

### Fixed
- Refactored app entrypoint so `app.py` is import-safe (`main()` + `if __name__ == "__main__":`).
