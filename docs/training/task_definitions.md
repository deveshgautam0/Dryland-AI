# Task Definitions — Real-data training and validation (Phase T1)

Project: Dryland AI — AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
Date: 2026-12-17
Branch: `real-training`
Label applied to all outputs in this phase: **PIPELINE DEMO, NOT DRYLAND** (existing Himachal Pradesh/Shimla files are real but Shimla is not a dryland; used only as a labelled pipeline demonstration until dryland data exists).

## 1. Step 1 — CGWB groundwater file profiling (raw output)

File profiled: `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv`
Provenance sidecar: `data/raw/cgwb/cgwb_groundwater_himachal_pradesh_2021_2025_hourly.csv.provenance.json` (`verified_real: true`)

### 1.1 Column names (21 columns), in file order

| # | Column | Units (from provenance) |
|---|--------|-------------------------|
| 1 | SlNo | — |
| 2 | Station | — |
| 3 | Agency | — |
| 4 | State LGD Code | — |
| 5 | State | — |
| 6 | District LGD Code | — |
| 7 | District | — |
| 8 | Tehsil | — |
| 9 | Block | — |
| 10 | Village | — |
| 11 | River | — |
| 12 | Basin | — |
| 13 | Tributary | — |
| 14 | Subtributary | — |
| 15 | SubSubtributary | — |
| 16 | Local River | — |
| 17 | Latitude | degrees |
| 18 | Longitude | degrees |
| 19 | RL_MSL | meters |
| 20 | Data Acquisition Time | datetime (dd-mm-yyyy HH:MM) |
| 21 | Groundwater Level Telemetry 6 Hourly (meter) | meters (provenance says "depth below ground level") |

Raw header line:
`SlNo,Station,Agency,State LGD Code,State,District LGD Code,District,Tehsil,Block,Village,River,Basin,Tributary,Subtributary,SubSubtributary,Local River,Latitude,Longitude,RL_MSL,Data Acquisition Time,Groundwater Level Telemetry 6 Hourly (meter)`

### 1.2 Date range, time step, station counts (full-file profile, 190,488 rows)

| Metric | Value |
|--------|-------|
| Total rows | 190,488 |
| Unique stations | 101 |
| Unique districts | 11: BILASPUR, CHAMBA, HAMIRPUR, KANGRA, KINNAUR, KULLU, LAHUL and SPITI, MANDI, SIRMAUR, SOLAN, UNA |
| Unique tehsils | 44 |
| Date range (parsed) | 2022-01-27 00:00 to 2025-11-09 18:00 |
| Unparseable timestamps | 0 |
| Predominant time step | 6 hours (matches "Telemetry 6 Hourly"); majority of gaps are 6 h, but see gaps below |
| Missing share per station (level column) | 0 of 101 stations have any missing value; 0 fully missing (0% missing everywhere) |
| RL_MSL | 100% NaN (all rows) — cannot convert depth to elevation |
| Level column NaN | 0 |
| Level negative values | 164,993 of 190,488 (86.6%) |
| Level min / max / mean | -229.604 / 407.498 / -19.3765 meters |
| Max gap within a single station (Ambwala) | 245 days 12 h |
| Min gap within Ambwala | 1 hour |

### 1.3 Stations inside Shimla district

**0 stations.** Case-insensitive match of `District == 'SHIMLA'`: 0 rows. No station named Shimla either. The CGWB file covers 11 Himachal Pradesh districts but **Shimla district is not among them**. Provenance spatial extent (west 75.0, south 30.0, east 79.0, north 33.0) is state-wide, not Shimla-specific.

> Honest consequence: Task A (station-level groundwater response forecast) cannot be done for Shimla district from this file — there are no Shimla-district groundwater labels.

### 1.4 Column-meaning verification (level column — depth below ground vs elevation)

I did **not** assume the meaning. Evidence:

- Provenance sidecar states: `"water level": "meters (depth below ground level)"`.
- RL_MSL (which would convert depth-below-ground to an elevation) is **100% NaN**, so no cross-check via elevation is possible.
- The level column itself: min = -229.604 m, max = 407.498 m, mean = -19.3765 m; **86.6% of values are negative**.
  - If the convention were strictly "depth below ground level" (positive downward), depths should be ≥ 0 (except artesian conditions). 86.6% negative values contradict a simple positive-down depth reading.
  - Negative values are instead consistent with an **elevation relative to a datum** (negative = below datum), OR with a depth stored with the opposite sign.

**Conclusion:** The provenance claims "depth below ground level," but the data distribution (86.6% negative) is inconsistent with that as a positive-down depth, and RL_MSL (needed to resolve it) is entirely missing. **The true sign convention is ambiguous/unverified.** No assumption is made about depth-vs-elevation anywhere in this phase; the raw column is treated as an unverified signed meter value.

### 1.5 Coordinate quality note (observed, not assumed)

Latitude max = 78.44 and longitude min = 30.93 appear in the data, which are implausible for Himachal Pradesh (expected lat ≈ 30–33°, lon ≈ 75–79°). Some rows appear to have lat/lon swapped or invalid. Not used for any modelling in this phase.

### 1.6 Forcing data overlap (IMD + NASA POWER Shimla)

| Source | File | Coverage | Variables |
|--------|------|----------|-----------|
| IMD rainfall (Shimla) | `data/raw/imd/imd_rainfall_shimla_2021_2022_daily.nc` (`verified_real: true`) | 2021-01-01 to 2022-12-31, 730 daily steps | rain (mm/day); lat 30.75–31.5, lon 76.75–77.5 |
| NASA POWER (Shimla point 77.181, 31.09) | `data/raw/nasa_power/nasa_power_shimla_2021_2022_daily.json` (`verified_real: true`) | 2021-01-01 to 2022-12-31, 730 daily records × 7 params | PRECTOTCORR, EVPTRNS, T2M, T2M_MAX, T2M_MIN, RH2M, WS2M |

**Forcing × groundwater overlap:** forcing ends 2022-12-31; groundwater begins 2022-01-27. Overlap window ≈ **2022-01-27 to 2022-12-31 (~10.5 months)**, and only state-wide — **not at any Shimla-district station (0 stations)**.

---

## 2. Task-definition table

| Task | Models | Input features | Target (label) | Where the real label comes from | Real label exists? | Honest limitation |
|------|--------|----------------|----------------|--------------------------------|--------------------|-------------------|
| A. Groundwater response forecast | LSTM, GRU, RF, XGBoost | Past rainfall, ET, temperature; static site features | Groundwater level at CGWB station, or change over next k days (k to be chosen, e.g. 1/7/30 days) | CGWB telemetry observations | **PARTIAL** — labels exist for 101 HP stations, but **0 in Shimla district**; forcing×groundwater overlap only ~10.5 months (2022) | No Shimla-district stations; forcing (IMD/NASA POWER) only 2021–2022 vs groundwater 2022–2025; level sign convention ambiguous (see §1.4); RL_MSL 100% NaN; max 245-day gaps |
| B. Recharge estimate | RF, XGBoost | Same as A | Recharge derived from water-level rise (water-table-fluctuation: recharge = specific yield × rise in level) | **Derived, NOT measured** — computed from CGWB labels where a rise occurs | **PARTIAL** — derivable where CGWB shows a rise | Requires a sourced specific yield (**UNRESOLVED**, none provided); target is an estimate with large uncertainty; must be labelled "derived" in every table |
| C. Site suitability | Decision Tree, CNN | Raster layers: slope, soil, land use, rainfall, drainage | Suitable / not suitable | Depends on Task C decision (user input blank) | **Undecided** — see §3 | With rule-based labels (Option B) the model only learns the rule — **NOT validated** real suitability |
| D. Optimal siting | Genetic Algorithm, RL | Simulator, constraints, budget | None (search problem, not supervised learning) | N/A | **NO** | Quality limited by the simulator (validated separately, Phase T7) |

---

## 3. Task C decision — undecided (three options)

The user input left Task C blank. The three options and what each needs:

| Option | What it needs | Status |
|--------|---------------|--------|
| **(A) Real structure locations** | A real list of existing water-harvesting structure locations (latitude, longitude, structure type, date built) for positive examples; negatives chosen from plausible-but-unstructured locations (with method documented, not guaranteed negatives) | **Not provided** — ask user |
| **(B) Documented site-selection guideline rules** | A real, citable site-selection guideline (e.g., ISRO/NRSC or Indian government source) with its criteria quoted and a full reference; labels built strictly from those rules | **Not provided** — if no verifiable guideline is found, mark UNVERIFIED and ask user; do not invent thresholds |
| **(C) Skip suitability** | Nothing | Available now |

Decision from user input: **undecided**. No option selected yet.

---

## 4. Minimum-data check

| Task | Stations | Days | Monsoon seasons (Jun–Sep) | Independent events | Sufficient for deep models? |
|------|----------|------|---------------------------|--------------------|-----------------------------|
| A — Shimla district specifically | **0** (no Shimla-district stations in CGWB) | n/a (no station labels) | 0 | 0 | **No — blocked** (no labels for Shimla district) |
| A — Himachal Pradesh state-wide (not Shimla) | 101 | 2022-01-27 to 2025-11-09 (~1,097 calendar days) but with max 245-day gaps; forcing overlap only ~10.5 months | 3 partial (Jun–Sep 2022, 2023, 2024) | Depends on rainfall events within forcing overlap (~10.5 months) | **Likely too small** for LSTM/GRU/CNN to beat baselines; say so if confirmed in T5 |
| B — Recharge | Same stations as A (where a rise occurs) | Same as A | 3 partial | Same as A | **Likely too small** for deep models; specific yield UNRESOLVED |
| C — Suitability | Depends on option | n/a | n/a | n/a | Undecided |
| D — Optimal siting | n/a (search) | n/a | n/a | n/a | Not applicable (not supervised) |

**Specific yield: UNRESOLVED** — none provided by the user. Task B cannot produce a physically-grounded recharge estimate until a specific yield value/source is supplied.

**Monsoon seasons (≥80% of days present, Jun–Sep) across all 101 stations:** 28 stations have ≥1 such season, 3 have ≥2, **0 have ≥3**. No station has three well-covered monsoon seasons, so no station can support a train/validation/test split with a monsoon in the test period. Deep models (LSTM/GRU/CNN) requiring multiple monsoon seasons are therefore not supportable on this Himachal data.

---

## 5. Phase T1b findings (using all 101 Himachal Pradesh stations as PIPELINE DEMO, NOT DRYLAND)

Shimla district has 0 CGWB stations (T1), so the demo uses **all 101 Himachal Pradesh stations** across 11 districts.

### 5.1 Data completeness per station (step 1 of T1b)

For each station: expected 6-hourly timestamps between first and last reading, present, missing, completeness share, gaps > 1 day, longest gap. Missing rows count as missing. Profile over all 190,488 rows.

| Metric | Value |
|--------|-------|
| Total stations | 101 |
| Stations with completeness > 90% | **0** |
| Stations with completeness > 80% | 1 (Amokhla, 0.806) |
| Stations with completeness > 70% | 3 |
| Stations with completeness > 60% | 16 |
| Stations with completeness > 50% | 38 |
| Best completeness | Amokhla, 0.806 (287 present / 356 expected) |
| Worst completeness | Upper Bangani, 0.078 (47 present / 603 expected) |
| Missing level values | 0 of 190,488 rows (0%) — every present row has a level reading |

Full per-station table saved to `/tmp/cgwb_completeness.csv`.

> **Honest consequence:** No station meets a 90% completeness bar. The best (Amokhla) is 80.6% with 38% of stations below 50%. Any modelling must use a much lower completeness threshold or impute heavily — neither is ideal.

### 5.2 Level sign check (step 2 of T1b)

**Constraint:** Forcing data (IMD + NASA POWER) covers only 2021–2022; groundwater covers 2022-01-27 to 2025-11-09. Overlap ≈ 2022-01-27 to 2022-12-31 (~10.5 months). NASA POWER local JSON contains **no numeric time-series values** (metadata only). Only IMD rainfall can be used, and only for 2022.

**Coordinate problem:** 51 of 101 stations have Longitude < 35 (clearly latitude stored in longitude column — fields swapped); 5 stations have Latitude > 78. Only **1 station (Dehar)** has coordinates inside the IMD grid cell range (lat 30.75–31.5, lon 76.75–77.5), and Dehar's completeness is only 0.38. Grid-cell assignment is therefore unreliable for nearly all stations.

**Analysis on Dehar (only station with valid IMD-grid coords), monthly 2022:**

| Month | Mean level (m) | Rainfall (mm) |
|-------|----------------|---------------|
| 2022-01 | NaN (no level data) | 215.8 |
| 2022-02 | −10.6119 | 60.7 |
| 2022-03 | −10.7210 | 4.4 |
| 2022-04 | −10.7226 | 5.1 |
| 2022-05 | −10.6008 | 54.3 |
| 2022-06 | −10.7496 | 92.9 |
| 2022-07 | −10.4390 | 352.3 |
| 2022-08 | −9.4360 | 287.0 |
| 2022-09 | NaN | 110.2 |
| 2022-10 | −4.7389 | 61.6 |
| 2022-11 | −5.2556 | 1.4 |
| 2022-12 | (not computed in sample) | — |

- Monsoon (Jun–Sep 2022): mean level −10.21 m, total rain 842 mm
- Post-monsoon (Oct–Dec 2022): mean level −6.44 m, total rain 64 mm
- **Level change (post − monsoon): +3.76 m (level rose / became less negative)**

**Interpretation:** The value numerically **rose** after the monsoon while rainfall collapsed, which is consistent with the water table rising after recharge under either of these interpretations:
  - value = elevation relative to a datum (negative = below datum); recharge raises elevation → value increases ✓
  - value = depth below ground stored with a negative sign (−depth); recharge reduces depth → −depth increases (less negative) ✓

It is **inconsistent** with "depth below ground level stored as a positive-down number" (which would require the value to fall after recharge).

**Verdict:** Evidence **tentatively supports "value rises when the water table rises"** (i.e., not a positive-down depth), BUT this is based on **one station (Dehar) at 38% completeness** with only ~10 months of overlap, and Dehar's coordinates may themselves be wrong given the widespread swap problem. Mark the sign convention **UNRESOLVED pending user confirmation** or a station with verified coordinates and full overlap.

### 5.3 Outliers (step 3 of T1b)

| Statistic | Value |
|-----------|-------|
| Global min | −229.604 m (station: Singhan) |
| Global max | 407.498 m (station: Kaza) |
| Records > +100 m | 1 (ShreeNainaDeviJi, 125.029 m) |
| Records < −100 m | 4,687 (5 stations: Pubowal 2,371; Singhan 2,126; Jhoron 188; ShreeNainaDeviJi 2; Kaza 1) |
| Records beyond ±300 m | 1 (Kaza, 407.498 m) |
| Records == 0 | 0 |

**Stations with any |level| > 100 m:** Pubowal, Singhan, Jhoron, ShreeNainaDeviJi, Kaza.

Extreme-record detail saved to `/tmp/cgwb_beyond300m.csv`.

**Proposed QC rules (thresholds taken from the data distribution; nothing removed yet):**
1. Flag `|level| > 300 m` for manual review (1 record: Kaza 407.498 m).
2. Flag `level < −100 m` for review (4,687 records, 5 stations) — plausible only in deep artesian/structural settings; needs verification.
3. Flag `level > +100 m` for review (1 record: ShreeNainaDeviJi 125.029 m) — implausible as depth below ground; plausible only as elevation.
4. Flag stations whose monthly mean level jumps by an implausible amount month-to-month (threshold TBD from data).
5. Flag `RL_MSL` (100% NaN) as unavailable — cannot convert depth to elevation.

**Nothing removed yet** — these are flags only.

### 5.4 Provenance corrections (step 4 of T1b)

The provenance sidecar (`data/raw/cgwb/...csv.provenance.json`, `verified_real: true`) contains two errors that must be corrected **in documentation** (the file itself is in `data/raw/` and must not be modified per the no-modify-data_raw rule):

| Field | Provenance claims | Actual (from profiling) | Correction |
|-------|-------------------|-------------------------|------------|
| temporal_extent.start_date | 2021-01-01 | 2022-01-27 | Change to 2022-01-27 |
| temporal_extent.end_date | 2025-12-31 | 2025-11-09 | Change to 2025-11-09 |
| variables_and_units.water level | "meters (depth below ground level)" | Sign ambiguous; 86.6% of values negative; RL_MSL 100% NaN | Mark **UNVERIFIED** pending sign-check (step 5.2) |

**Who wrote the description:** Per the provenance `"retrieved_by": "manual python script (urllib via NWIC CKAN API)"` — the description was written by the person who ran the manual retrieval script, sourcing the field description from the NWIC/CKGAN API record. It is **not** an independently verified physical description.

The provenance file is left untouched; corrections are recorded here and in `docs/validation/`.

### 5.5 Forcing-data plan at each station (step 5 of T1b — not yet run)

| Source | Product | Native resolution | Local coverage | Coverage needed (2022–2025) | Requests needed |
|--------|---------|-------------------|----------------|----------------------------|-----------------|
| IMD (imdlib) | Daily rainfall (mm/day) | ~0.25° × 0.25° (~25 km) | 2021-01-01 to 2022-12-31 (local file only) | 2022-01-27 to 2025-12-31 | 1 request per grid cell (or per station) via imdlib `get_data(var_type='rain')`; 2023–2025 not yet fetched |
| NASA POWER | Daily T2M, EVPTRNS, PRECTOTCORR, etc. | Point API (native ~0.5°×0.625°, interpolated to point) | 2021-01-01 to 2022-12-31 (local JSON has metadata only, no values) | 2022-01-27 to 2025-12-31 | 1 multi-parameter request per station per year (or per station total); 2023–2025 not yet fetched |

**IMD grid-cell sharing (computed from raw lat/lon, UNRELIABLE due to coordinate swap):**
- Only **6 unique IMD grid cells** are touched by the 101 stations.
- Cell (31.5, 76.75) alone holds **79 of 101 stations**.
- **However**, 51 stations have swapped lat/lon, so these cell assignments are **not trustworthy** — station-to-cell mapping must be redone after coordinate verification.

**Number of requests (upper bound, before dedup):**
- IMD: ~6 grid cells × (2022–2025 = 4 years) = ~24 imdlib calls (or up to 101 if done per station).
- NASA POWER: 101 stations × 4 years = ~404 point requests (can batch parameters per station).
- NASA POWER has rate limits; IMD imdlib may be slow/blocked. Both need to be respected; requests that fail twice → stop for that source and write manual download instructions.

**Forcing × groundwater overlap problem:** even after fetching, IMD/NASA POWER forcing beyond 2022 would need to be obtained; groundwater runs to 2025-11 but local forcing stops at 2022-12. The overlap for any station is at most ~10.5 months (2022).

### 5.6 Minimum-data check (updated)

| Task | Stations usable | Days usable | Monsoon seasons (Jun–Sep) | Sufficient for deep models? |
|------|----------------|-------------|---------------------------|-----------------------------|
| A — Shimla district specifically | **0** (no Shimla-district stations) | 0 | 0 | **No — blocked (no labels)** |
| A — Himachal Pradesh state-wide | 101 (but max 80.6% completeness, coords unreliable) | ~1,097 calendar days but with max 245-day gaps; forcing overlap only ~10.5 months (2022) | 3 partial (2022, 2023, 2024 — but forcing only 2022) | **Likely too small / blocked** (no forcing for 2023–2025 locally; coords unreliable) |
| B — Recharge | Same as A (where a rise occurs) | Same as A | 3 partial | **Likely too small**; specific yield UNRESOLVED |
| C — Suitability | Undecided (Task C choice pending) | n/a | n/a | Undecided |
| D — Optimal siting | n/a (search) | n/a | n/a | Not applicable (not supervised) |

**Specific yield: UNRESOLVED** — none provided by the user. Task B cannot produce a physically-grounded recharge estimate until a specific yield value/source is supplied.

**Monsoon seasons (≥80% of days present, Jun–Sep) across all 101 stations:** 28 stations have ≥1 such season, 3 have ≥2, **0 have ≥3**. No station has three well-covered monsoon seasons, so no station can support a train/validation/test split with a monsoon in the test period. Deep models (LSTM/GRU/CNN) requiring multiple monsoon seasons are therefore not supportable on this Himachal data.

---

## 6. Phase T1c dryland-candidate states from NWIC CKAN listing (step 6 — not downloaded)

Queried `https://nwdp.nwic.gov.in/api/3/action/package_search?q=groundwater%20telemetry&rows=100` (135 packages returned). Ground Water Level (Telemetry) datasets exist for many states, most with a 1991–2020 historical resource and/or a 2021–2025 (sometimes 2026–2030) resource. None downloaded.

States whose GW telemetry dataset includes a **dryland region** (per the task examples: Rajasthan, Gujarat, Maharashtra, Karnataka, Andhra Pradesh, Telangana — plus Haryana, Punjab, Madhya Pradesh, Tamil Nadu which are also semi-arid/dryland-prone):

| State | GW telemetry time ranges available (from CKAN listing) | Dryland region? |
|-------|-------------------------------------------------------|-----------------|
| Rajasthan | 1991–2020, 2021–2025 | Yes |
| Gujarat | 1991–2020, 2021–2025 | Yes |
| Maharashtra | 1991–2020, 2021–2025, 2026–2030 | Yes |
| Karnataka | 1991–2020, 2018–2020, 2021–2022, 2021–2025 | Yes |
| Andhra Pradesh | 1991–2020, 2021–2025 | Yes |
| Telangana | 1991–2020, 2021–2025, 2026–2030 | Yes |
| Haryana | 1991–2020, 2021–2025, 2026–2030 | Yes (semi-arid) |
| Punjab | 1991–2020, 2021–2025 | Yes (semi-arid) |
| Madhya Pradesh | 1991–2020, 2021–2025, 2026–2030 | Yes (parts) |
| Tamil Nadu | 1991–2020, 2021–2025, 2026–2030 (monthly 1992–2026) | Yes (parts) |

Other states with GW telemetry (not dryland examples): Himachal Pradesh (2021–2025 — current demo), Odisha, Uttarakhand, Meghalaya, Goa, Puducherry, Mizoram, Manipur, Tripura, Nagaland, Assam, Bihar, Kerala, Jharkhand, Chhattisgarh, West Bengal, Delhi, Uttar Pradesh.

**None downloaded yet.** Downloading any of these is a future (Phase T2+) decision requiring user approval of the study area.

---

## 7. What the Himachal demo data CAN and CANNOT support (step 7)

Plain table based on all profiling above (101 stations, PIPELINE DEMO, NOT DRYLAND).

| Question | Supported? | Evidence |
|----------|-----------|----------|
| Station-level groundwater labels for Shimla district | **No** | 0 CGWB stations in Shimla district (T1) |
| Station-level labels for Himachal Pradesh state-wide | **Yes, weak** | 101 stations, but max completeness 80.6%, 38% below 50%, coordinates unreliable (51 swapped lat/lon) |
| ≥3 monsoon seasons (≥80% days) for train/val/test split | **No** | 0 stations have 3 such seasons; max 2 (reports/training/cgwb_station_completeness.csv) |
| Forcing × groundwater overlap beyond ~10.5 months | **No** | Forcing (IMD/NASA POWER) only 2021–2022 locally; groundwater runs to 2025-11 |
| NASA POWER numeric values available locally | **No** | Local JSON has metadata only; values live under `properties.parameter` but only for 2021–2022 (730 daily × 7 params) |
| IMD rainfall beyond 2022 locally | **No** | Local NetCDF covers 2021–2022 only |
| Level sign convention (depth-below-ground vs elevation) | **UNRESOLVED** | CKAN metadata ambiguous ("Aquifer Level" + "Groundwater Depth Measurements"); all-station sign test nearly split (41 rise / 45 fall / 1 flat of 87 qualifying stations) — reports/training/cgwb_station_sign_test.csv |
| QC-flagged extreme levels (|level|>100 m) identified | **Yes** | 4,688 records (2.46%), 5 stations — flags only, nothing removed — reports/training/cgwb_qc_outliers_per_station.csv |
| Corrected station coordinates (swap/flagged) | **Yes** | 45 original, 48 swapped, 8 unexplained — reports/training/cgwb_station_coordinates_corrected.csv |
| RL_MSL usable to convert depth↔elevation | **No** | 100% NaN |

**Bottom line for the Himachal demo:** No station has three well-covered monsoon seasons, forcing overlaps groundwater only ~10.5 months (2022), coordinates are unreliable for half the stations, and the level sign convention is unresolved. The Himachal data can support a **code-correctness pipeline demonstration only** — not a train/validation/test evaluation with a monsoon in the test period, and not a dryland result. Any dryland evaluation requires a real dryland study area + bounding box + downloaded dryland-state GW telemetry (e.g., Rajasthan, Gujarat, Maharashtra, Karnataka, Andhra Pradesh, Telangana) plus corresponding forcing data.

---

## 8. Decisions needed from the user

1. **Study area:** not decided. Currently using Himachal Pradesh files as **PIPELINE DEMO, NOT DRYLAND**. Confirm whether to continue with HP as a demo or wait for a real dryland study area + bounding box.
2. **Task C (site suitability):** undecided. Choose A (real structure locations), B (documented guideline rules — needs citable source), or C (skip suitability).
3. **Specific yield:** none provided → **UNRESOLVED**; Task B target remains an unverified derived estimate until supplied.
4. **Level sign convention:** UNRESOLVED (step 5.2/7 tentative support only — nearly split 41/45). User to confirm whether the level value rises or falls when the water table rises.
5. **Coordinate reliability:** 51 stations have swapped lat/lon; 8 stations remain unexplained after swap. User to confirm whether coordinates can be trusted or need re-sourcing.

All outputs in this phase are labelled **PIPELINE DEMO, NOT DRYLAND**. I do not claim the system is validated.
