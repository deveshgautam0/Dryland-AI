# Dryland Water Harvesting — Dryland AI

**An end-to-end, AI-based decision-support system for planning sustainable water harvesting in the drylands of India.**

> **Author:** Devesh Gautam ([github.com/deveshgautam0](https://github.com/deveshgautam0)) · **License:** MIT · **Python:** 3.11+ · **Repo:** [deveshgautam0/Dryland-AI](https://github.com/deveshgautam0/Dryland-AI)

An expert picks **any dryland location in India** — by clicking a point on the map, entering coordinates, choosing a state → district → sub-district boundary, or uploading a polygon. The system fetches that location's real data, runs the hydrological simulation and ontology-based reasoning, and returns **water retention efficiency, groundwater recharge impact, a suitability map, and long-term sustainability predictions** for that exact place. No region is baked in.

---

## The problem it solves

India's arid and semi-arid regions — Rajasthan, western Gujarat, parts of Tamil Nadu and Andhra Pradesh, and the interior rain-shadow zones — face a chronic mismatch: rain is scarce, erratic, and largely lost as surface runoff or evaporation before it can be stored. The same land, with the right small-scale **water-harvesting structures** — check dams, farm ponds, contour trenches, and percolation tanks — placed at the right places, can capture that water, raise retention, and recharge the groundwater that villages depend on.

The hard part is **deciding where to build, and what to build**, for a specific named place, from real data rather than assumptions. Answering that requires stitching together many kinds of data — rainfall and evapotranspiration, soil, land use, elevation, groundwater levels, and administrative boundaries — into a spatial model, simulating several structures under several climate scenarios, reasoning over the results, and presenting an actionable recommendation per village or watershed.

That stitching-together is what this project is. It is not a single model or a single plot. It is a **complete, reproducible pipeline** that takes any dryland location in India and returns, end to end, the four key outputs the project specification calls for:

- **Water retention efficiency** of a candidate set of structures
- **Groundwater recharge impact** over time
- **Suitability maps** for harvesting structures
- **Long-term sustainability predictions** under climate scenarios

…delivered as interactive maps, a rule-based reasoning layer, an optimisation step, and per-village recommendation reports.

---

## What the system is, in one breath

A research implementation that turns **open spatial and hydrological data** into **structure-siting and water-availability decisions** for dryland India. Four ideas run through every layer:

1. **Location-agnostic by design.** You pick *any* location in India and every page fetches *that* location's data. No fixed region, no defaults. A real CGWB monitoring-station catalogue (Himachal Pradesh, clearly named as a development dataset) is one *optional* input, not the product.
2. **Real data, recorded and hashed.** Every layer is read or fetched from a named source and written to `data/raw/` with its request URL, fetch date, and SHA-256 in `MANIFEST.json`. Each layer reports its state: *loaded* or *not available (with a reason)*. Pages never invent values — a missing layer shows an explicit missing-input message.
3. **Physics + rules first, ML on top.** Runoff, water balance and structure behaviour come from hydrology (SCS-CN, water balance). Ontology-based SPARQL reasoning decides what is *suitable*; machine-learning models add *prediction*; a Genetic Algorithm finds the *best combination* of structures under a budget. Each layer is honest about its limits.
4. **End to end, one place to look.** A 13-page Streamlit dashboard walks you from *choosing a location* to *reading a recommendation report* and *exporting it*, and every page works for whatever location you picked — or states exactly which input is missing.

### The pipeline, end to end

The system implements the flow from the project specification, section by section:

```
[Open Data]        →  [Preprocessing]    →  [Ontology Modeling]
 (7 real sources)      (CRS, alignment)      (OWL + RDF + SPARQL)
                                                        │
[Stakeholder        ←  [Output Maps &      ←  [SPARQL Reasoning]
 Decision Support]       Reports]                 (rule R1 + per-layer facts)
        │
        └──────── [ML / AI Simulation] ────────►
                  LSTM·GRU·RF·XGBoost·GA·RL·CNN·DT
```

Read it left to right: real data is collected and aligned, lifted into a knowledge graph, simulated, reasoned over, optimised, and turned into maps, reports, and RDF that a planner — or an external platform such as a Jal Shakti-style dashboard — can consume.

---

## The dashboard

The user interface is a 13-page Streamlit application: Overview, Study Area, Geographic Map, Environmental Data, Structures, Scenario Configuration, Simulation Execution, AI Predictions, Optimisation, Scenario Comparison, SPARQL Reasoning, Reports & Export, and About & Limitations. The screenshots below are from the live dashboard; each page works for the location you choose, or names exactly which input is missing.

**1 · Study Area — pick any location in India**
Select a real CGWB monitoring station (from the clearly-named development catalogue) **or** define a custom location in India. The boundary provenance checker records how each station's coordinates were verified — for example, station *Shah Talai* (Bilaspur) carries status `fixed_swap`: the source file's latitude/longitude fields were swapped, and the corrected coordinates were verified to fall inside the state boundary *and* inside the named district polygon. Optional analysis assumptions (e.g. analysis area) are explicitly user-provided and are not measured watershed properties.

![Study Area Selection](docs/dashboard/screenshots/dashboard_study_area.png)

**2 · Overview — what this run will show**
The first screen: the current selection, what the dashboard displays (only real records where files exist — simulation outputs only when real inputs are loaded, otherwise an empty state), and the known limits of this run (e.g. groundwater level sign unresolved; SRTM DEM / NBSS&LUP not loaded; no dryland study area selected yet).

![Dashboard Overview](docs/dashboard/screenshots/dashboard_overview.png)

**3 · Environmental Data — the real layers for this location**
Per-layer real data: CGWB groundwater records and NASA POWER / IMD rainfall files, each with its source file. No random or demo values are generated — missing layers are reported as missing, with a pointer to the Study Area page.

![Environmental Data](docs/dashboard/screenshots/dashboard_environmental_data.png)

**4 · SPARQL Reasoning — ontology-driven suitability**
Ontology rules (R1 and beyond) evaluated over the RDF knowledge graph built for the selected location: which rules fired, which could not be evaluated, and why.

![SPARQL Reasoning](docs/dashboard/screenshots/dashboard_sparql_reasoning.png)

The remaining pages — Geographic Map, Structures, Scenario Configuration, Simulation Execution, AI Predictions, Optimisation, Scenario Comparison, Reports & Export, and About & Limitations — complete the loop from **inputs → simulation → reasoning → recommendation → export**.

---

## Detailed technical structure

The codebase is organised as twelve cooperating packages under `src/`, plus the ontology, data, and dashboard layers.

```
data sources          acquisition           knowledge graph         simulation
┌──────────┐  ┌──────────────────┐  ┌───────────────────────┐  ┌──────────────────┐
│ IMD      │  │ data_acquisition │  │ ontology (OWL/RDF/SPARQL)│ │ simulation       │
│ NASA PWR │─▶│  · clients       │─▶│  · graph_builder       │─▶│  · SCS-CN runoff│
│ CGWB     │  │  · processors    │  │  · knowledge_graph     │  │  · water balance│
│ Bhuvan   │  │  · location_loader│ │  · sparql_queries      │  │  · structures   │
│ SRTM     │  │  · per-layer cache + manifest │  · triple_store       │  · climate scens│
│ NBSS&LUP │  │ preprocessing    │  reasoning (rule R1 …)    │  · GA optimiser   │
│ India WRIS│ │  · CRS/align/QA  │  └──────────────┬───────────┘  · evaluation   │
└──────────┘ └──────────────────┘                  │                    └──────┬─────────┘
                                                    ▼                    ▼
                                          ┌──────────────────────────────────┐
                                          │ models: LSTM·GRU·RF·XGBoost      │
                                          │        GA·RL·CNN·Decision Tree   │
                                          └──────────────┬───────────────────┘
                                                         ▼
                              gis (watershed, suitability, spatial graph)
                                                         │
                                          ┌──────────────┴───────────────┐
                                          ▼                              ▼
                              reporting (PDF/HTML, RDF export, Jal Shakti)
                                          │
                                          ▼
                              dashboard (Streamlit, 13 pages) → export
```

### Package by package

| Package under `src/` | Responsibility |
|---|---|
| `data_acquisition/` | Download and stage every source (IMD, NASA POWER, CGWB, Bhuvan, SRTM, NBSS&LUP, India Water Portal). The **per-location data loader** fetches or reads NASA POWER point series, the nearest IMD grid cell, DEM tiles, soil, land use, and the nearest groundwater wells **with distances** (no cross-region wells), caches to `data/raw/`, and records request URL + fetch date + SHA-256 in `MANIFEST.json`. Each layer reports *loaded / not available (reason)*. |
| `preprocessing/` | CRS validation and re-projection to a common UTM, meteorological alignment, normalisation, quality-assurance. No silent interpolation. |
| `ontology/` | `DrylandHarvesting.owl`, RDF knowledge-graph builder, SPARQL query engine, and an rdflib (or Fuseki/RDF4J) triple-store backend. |
| `reasoning/` | Rule engine that evaluates ontology rules (R1 and beyond) against per-location facts; reports which rules fired and which were not evaluable, and why. |
| `gis/` | D8 watershed delineation, slope/aspect, derived study-area attributes, suitability, and spatial-graph construction. |
| `models/` | Eight AI model types — LSTM, GRU, Random Forest, XGBoost (runoff/recharge/water yield); Genetic Algorithm, Reinforcement Learning (structure siting); CNN, Decision Tree (suitability classification). |
| `simulation/` | SCS-CN runoff, water balance, the four structure models, climate-scenario water availability, GA optimisation, and evaluation metrics. |
| `validation/` | CGWB observation and cross-dryland-region validation gates. |
| `reporting/` | PDF/HTML recommendation reports per village/watershed, chart generation, RDF export per run, and the Jal Shakti Abhiyan interface. |
| `visualization/` | Static map export and web-map (Leaflet) export. |
| `dashboard/` | The 13-page Streamlit application that ties everything together. |
| `utils/` | Logging, configuration, provenance, and data-status helpers used everywhere. |

### How the code maps to the specification

| Specification section | What it asks for | Where it lives |
|---|---|---|
| **1 · Problem & objectives** | Simulate the impact of water-harvesting structures; produce water retention efficiency, recharge impact, suitability maps, long-term sustainability predictions | `src/simulation/`, `src/gis/`, `src/reporting/` |
| **2 · Data collection & preprocessing** | Multi-layer spatial + hydrological data; reproject to a common CRS (WGS84/UTM); normalise/interpolate; generate slope, aspect, watershed boundaries | `src/data_acquisition/`, `src/preprocessing/`, `src/gis/watershed.py` |
| **3 · Ontology & knowledge representation** | SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML; OWL + RDF + SPARQL reasoning; RDF export per run | `ontology/DrylandHarvesting.owl`, `src/ontology/`, `src/reasoning/` |
| **4 · AI model design & simulation** | LSTM/GRU, RF/XGBoost, GA/RL, CNN/DT; the five-step simulation workflow; validation against CGWB observations with cross-region cross-validation | `src/models/`, `src/simulation/`, `src/validation/` |
| **5 · Visualisation, deployment & decision support** | QGIS/GeoServer, Streamlit dashboard, CesiumJS/Kepler.gl; recharge maps, year-wise water availability under climate scenarios, per-village/watershed reports; RDF export; Jal Shakti integration interface | `src/visualization/`, `src/dashboard/`, `src/reporting/` |

---

## Data sources

The system consumes seven open sources, mapped to the specification's dataset table:

| Data type | Source | Format | Role in the pipeline |
|---|---|---|---|
| Rainfall, evapotranspiration | **IMD** (gridded), **NASA POWER** (point) | CSV / GeoTIFF / JSON | Forcing: rainfall and ET drive runoff and water balance |
| Soil type & infiltration | **NBSS&LUP (ICAR)** | Shapefile | Curve-number selection; infiltration capacity |
| Land use & vegetation | **Bhuvan NRSC** | GeoTIFF | Runoff/infiltration modifiers; suitability context |
| Elevation & slope | **SRTM DEM** | GeoTIFF | Slope, aspect, watershed delineation |
| Groundwater levels | **CGWB** | CSV | Validation target; long-term trend baseline |
| Administrative & hydrological units | **India Water Portal / India-WRIS** | Shapefile / GeoJSON | Study-area boundaries, village/watershed reporting |

All layers are re-projected to a **common UTM CRS**, recorded on every output. Per-file provenance — source, request URL, fetch date, and SHA-256 — is written to `data/raw/MANIFEST.json`. The data files themselves are **not tracked in git** (size/licence); the manifest and the `data/raw/**` provenance sidecars are. Each dashboard layer shows its own legend, source, and CRS.

### Methods, in brief

- **Runoff** — SCS-CN (USDA NRCS TR-55): `Q = (P − 0.2S)² / (P + 0.8S)` where `P > 0.2S`, `S = 1000/CN − 10`. CN range 1–99; initial-abstraction ratio 0.2.
- **Water balance** — `net availability = P − ET`; `ΔS = P − ET − runoff − infiltration`.
- **Structures** — check dam, farm pond, contour trench, percolation tank; each with trap efficiency, fill factor, infiltration rate and side slope (literature values, flagged per-parameter).
- **Optimisation** — a Genetic Algorithm searches structure combinations to maximise simulated harvested volume under a budget constraint.
- **Watershed** — D8 flow direction/accumulation and delineation on the DEM, with a documented outlet rule and comparison against a published watershed's area and outlet.

Parameter provenance (verified / assumed / unverified, with citations) is documented in `docs/validation/parameter_sources.md`.

---

## What changed in this release

The system was re-architected from a fixed-region demo into a **location-agnostic, end-to-end** one. Everything below is implemented and integrated; every fixed-region default and piece of wording has been removed.

**1a · Location-agnostic dashboard**
- Removed all fixed-region UI, defaults, and wording.
- India overview as the first screen.
- NWIC administrative-boundary loader with an explicit missing-file message that says exactly where to put the file.
- Boundary provenance checker (CRS/geometry/field validation, provenance + SHA-256 recorded per boundary; per-station coordinate status and evidence, e.g. `fixed_swap`).
- Coordinates, state → district → sub-district picker, and polygon upload all write one shared, canonical study-area record.
- Map click proposes a point, validated to be inside India and on land.
- Playwright screenshots capture and describe the rendered pages.

**1b · Per-location data & integrity**
- Per-location NASA POWER and IMD status for the chosen point.
- DEM / soil / land use clipped to the location, with recorded provenance (source tile, request, date, SHA-256).
- Nearby groundwater observations reported **with distances** — no cross-region wells pulled in to fake coverage.
- Missing-input messages on every page: each page works for the chosen location or states exactly which input is missing.

**1c · Model discipline**
- Per-model training-domain checks: before any model predicts, the location is compared to the model's training regions (distance + climate range). If outside, the page says so and **falls back to the physics/rule layer** — no silent extrapolation.

**Phases 2a–2i · Terrain, soil, land use & derivation**
- **2a** — Acquire/clip DEM, soil, land use to the location.
- **2b** — All outputs written to a **common UTM CRS**, recorded on every artefact.
- **2c** — **Terrain and watershed products**: slope, aspect, flow direction, watershed boundaries, catchment area, documented outlet rule.
- **2d** — **Comparison against a published real watershed** (area and outlet).
- **2e** — **Derived study-area attributes** (catchment, slope, soil, land use, rainfall); the user-typed catchment area is replaced by the derived one, with the override labelled.
- **2f** — **R1 and suitability evaluable per location** from the real layers.
- **2g** — **Offline tests on real cached data for two dryland locations** (Jodhpur and Anantapur) plus out-of-India rejection; network stays off in tests.
- **2h** — **Layer legends, sources, CRS, and screenshots** for every dashboard layer.
- **2i** — **Full pytest run and dashboard smoke test.**

**Outputs**
- A **suitability map** and a **long-term sustainability output** are produced per location.

**Validation**
- A **CGWB and cross-dryland-region validation** workflow (gated metrics, synthetic-only fixtures, blocked until real dryland observations are supplied).

---

## Installation

```bash
# 1. Clone
git clone https://github.com/deveshgautam0/Dryland-AI.git
cd Dryland-AI

# 2. Virtual environment (Python 3.11+)
python3.11 -m venv .venv
source .venv/bin/activate

# 3. Core, then optional and dev dependencies
pip install -r requirements.txt
pip install -r requirements-optional.txt   # TensorFlow, XGBoost, Streamlit, Jupyter
pip install -r requirements-dev.txt          # ruff, coverage, pytest plugins
```

### Data

Real data files (IMD GRDs, CGWB CSV, NASA POWER series, Bhuvan GeoTIFF, India Water Portal zips) are **not tracked in git**. `data/raw/MANIFEST.json` records SHA-256 hashes and provenance for everything present. Place source files under `data/raw/<source>/` with their `.provenance.json` sidecars; the loader reports per-layer availability automatically. See `docs/DATA_CATALOG.md` for the extended catalogue and access methods.

### Environment variables

Create `.env` from `.env.example` for provider credentials (IMD, NASA POWER / EarthData, Bhuvan, CGWB, India Water Portal). **Never commit `.env`.**

---

## Quick start

```bash
# Run the dashboard
python -m streamlit run src/dashboard/app.py        # http://localhost:8501

# Run the test suite
python -m pytest tests/ -q

# Run real-data tests (skip automatically if the files are absent)
python -m pytest tests/ -m real_data -q
```

Or use the `Makefile` targets: `make setup`, `make test`, `make test-real`, `make lint`, `make dashboard`, `make e2e`.

---

## Repository layout

```
Dryland-AI/
├── README.md                  # This file
├── LICENSE                    # MIT
├── CITATION.cff               # Machine-readable citation
├── CONTRIBUTING.md · SECURITY · DEPLOYMENT.md · Makefile
├── requirements{,-dev,-optional}.txt · environment.yml · pyproject.toml
├── configs/                   # settings, data_sources, parameters, model_config, study_area
├── ontology/
│   ├── DrylandHarvesting.owl
│   └── rules/                 # R1 and other SPARQL rules
├── src/
│   ├── data_acquisition/      # clients, processors, per-location loader, manifest
│   ├── preprocessing/         # CRS, alignment, normalisation, QA
│   ├── ontology/              # OWL, RDF graph, SPARQL, triple store
│   ├── reasoning/             # rule engine (R1 …)
│   ├── gis/                   # watershed, derived attributes, suitability, spatial graph
│   ├── models/                # LSTM·GRU·RF·XGBoost·GA·RL·CNN·DT
│   ├── simulation/            # SCS-CN, water balance, structures, scenarios, GA, metrics
│   ├── validation/            # CGWB + cross-dryland validation gates
│   ├── reporting/             # PDF/HTML reports, RDF export, Jal Shakti interface
│   ├── visualization/         # static + web map export
│   ├── dashboard/             # Streamlit app (13 pages)
│   ├── training/              # frozen splits, station coords
│   ├── integration/           # end-to-end pipeline wiring
│   └── utils/                 # logging, config, provenance, data status
├── data/                      # raw / processed / generated / interim (raw not tracked, except MANIFEST.json)
├── tests/                     # unit / integration / e2e / validation (~115 test files)
├── docs/                      # architecture, data catalog, compliance, training, dashboard screenshots
├── notebooks/ · scripts/ · deploy/ · reports/ · outputs/
└── .github/                   # CI, issue/PR templates, dependabot
```

---

## Configuration

| File | Purpose |
|---|---|
| `configs/settings.yaml` | Project metadata, data mode, directories, logging, triple-store backend |
| `configs/data_sources.yaml` | The seven sources and their status |
| `configs/parameters.yaml` | SCS-CN and structure parameters, each flagged `VERIFIED_FROM_SOURCE / ASSUMED / UNVERIFIED_CITATION / PLACEHOLDER` |
| `configs/model_config.yaml` | AI model hyperparameters |
| `configs/study_area.yaml` | Default study-area hints (no fixed region) |

Environment variable **names** (values live only in `.env`, never committed): `IMD_API_KEY`, `NASA_POWER_API_KEY`, `NBSSLUP_PASSWORD`, `BHUVAN_API_KEY`, `CGWB_API_KEY`, `INDIA_WATER_PORTAL_API_KEY`, `EARTHDATA_PASSWORD`, `USGS_API_KEY`, and matching `*_PASSWORD` keys.

---

## Validation status (stated plainly)

The pipeline is **complete and runs end to end** for any chosen location. What is not yet complete is **field validation**: machine-learning and optimisation results are simulation / design-exploration estimates, not predictions proven against field groundwater. No model has demonstrated skill over a persistence baseline on real dryland observations yet, and the CGWB groundwater level sign is reported as metres without a confirmed physical interpretation. These are the honest gaps, tracked in `docs/final/incomplete_requirements.md` and `docs/validation/`. Treat every number the system produces as an **informed estimate with stated assumptions**, not a measured fact — and check the per-layer availability panel before relying on any result for a specific site.

---

## Contributing

Development rules (from `CONTRIBUTING.md`):

1. The project specification is the authoritative source.
2. **Never fabricate** datasets, measurements, model results, or references.
3. Never substitute synthetic observations for genuine measurements.
4. Document every assumption and scientific constant.
5. State units for every physical variable; record the CRS for every spatial output.
6. Keep raw data immutable; separate `raw / processed / generated`.
7. Add automated tests for calculations and data processing.

## Security

**Never commit API keys, passwords, or tokens.** Provider credentials belong in `.env` only, and `.env` is git-ignored. Report suspected vulnerabilities through the GitHub issue tracker.

## License

MIT. Copyright (c) 2026 Devesh Gautam.

## Citation

```bibtex
@software{dryland_water_harvesting_2026,
  author = {Devesh Gautam},
  title  = {Dryland Water Harvesting — AI-Based Sustainable Water Harvesting Simulation},
  year   = {2026},
  version= {0.1.0},
  url    = {https://github.com/deveshgautam0/Dryland-AI}
}
```

## References

1. USDA NRCS. *TR-55: Urban Hydrology for Small Watersheds*, 2nd ed., 1986 — SCS-CN runoff method.
2. Chow, Maidment & Mays. *Applied Hydrology*. McGraw-Hill, 1988.
3. NASA POWER — https://power.larc.nasa.gov/
4. India Meteorological Department (IMD) gridded rainfall — https://mausam.imd.gov.in/
5. Central Ground Water Board (CGWB) — https://cgwb.gov.in/
6. Bhuvan / NRSC LULC — https://bhuvan.nrsc.gov.in/
7. India Water Portal / India-WRIS — https://indiawater.gov.in/
8. OWL/RDF/SPARQL standards; SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML ontology families.
