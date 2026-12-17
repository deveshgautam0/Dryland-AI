# End-to-End Demonstration Instructions — Dryland AI

Reproducible demonstration of the implemented system's capabilities. Every
command is run from the repository root:
`/Users/deveshgautam/Desktop/Dryland AI`

## What this demonstration shows

A single small study area (synthetic test fixture) runs through the
available pipeline stages:

1. Data ingestion (synthetic CGWB CSV read by a client; raw file unchanged)
2. Preprocessing (CRS validation/reprojection, time-series alignment)
3. Ontology representation (DrylandHarvesting.owl loaded; triples added)
4. [GAP] Semantic queries — BROKEN (SPARQL FILTER syntax bug; documented)
5. AI model inputs (DataToAIAdapter)
6. AI model execution (all 10 models trainable on synthetic data only;
   TensorFlow and XGBoost installed; no model trained on real data)
7. Water-harvesting simulation (check dam + farm pond; water balance closes)
8. Optimisation (GA + RL within an assumed INR budget)
9. Scenario comparison (baseline vs intervention; improvement over baseline)
10. Geospatial map rendering (static PNG, SIMULATED provenance)
11. Dashboard (Streamlit app + all 12 pages load)
12. Downloadable report (JSON; numbers match the simulation output)

## Real datasets used

None. All `data/raw/*` and `data/processed/*` directories contain only
`.gitkeep`. No genuine data has been downloaded for any of the 7 sources
(IMD, NASA POWER, NBSS&LUP, Bhuvan, SRTM, CGWB, India Water Portal).
Access to every source is UNVERIFIED.

## Test / synthetic data used

All demonstration data is a synthetic test fixture in
`configs/experiments/e2e_demo.yaml` (7 daily rainfall/ET steps, soil group C,
agricultural land use, 10,000 m² catchment). It is labeled
`data_source: synthetic_test_fixture` and is never presented as a real
observation or field measurement.

## AI models actually trained (on synthetic data only — NOT validated)

All 10 models are implemented and trainable on synthetic data (TensorFlow and XGBoost
are installed; none are blocked by missing framework). None are trained on real data;
no model is field-validated.

- AI-001 LSTM (water yield) — trained + predicts (synthetic)
- AI-002 GRU (water yield) — trained + predicts (synthetic)
- AI-003 Random Forest (runoff) — trained + predicts (synthetic)
- AI-004 XGBoost (runoff) — trained + predicts (synthetic)
- AI-005 Random Forest (recharge) — trained + predicts (synthetic)
- AI-006 XGBoost (recharge) — trained + predicts (synthetic)
- AI-007 Genetic Algorithm — runs optimisation (from-scratch implementation, synthetic)
- AI-008 Reinforcement Learning — runs optimisation (Q-learning, synthetic)
- AI-009 CNN (suitability) — trained + predicts (synthetic)
- AI-010 Decision Tree (suitability) — trained + predicts (synthetic)

None of the above are trained on real data; no model is field-validated.

## Simulations actually executed

- Check dam (cd_001) and farm pond (fp_001) simulation over the 7-step
  synthetic series; water balance closes (max error < 1 mm); storage stays
  within [0, capacity]; zero rainfall produces zero runoff.

## Features that remain incomplete

- Stage 4 SPARQL semantic queries: invalid FILTER in
  `src/ontology/sparql_queries.py` (bare triple pattern inside FILTER); all
  get_* queries fail to parse. The `}}` double-brace typo was fixed, but the
  FILTER bug remains.
- No genuine data for any source; IMD `imdlib` 0.4.0 unavailable on PyPI
  (only 0.1.21 installable; code references `imdlib.DataNotAvailableError`
  which 0.1.21 lacks).
- `src/gis/` and `src/reasoning/` are stubs (only `__init__.py`).
- Visualisation: static matplotlib PNG only; QGIS, GeoServer, and 3D
  (CesiumJS/Kepler.gl) not started.
- No automatic backend-to-dashboard value propagation (dashboard reads
  `st.session_state`, populated manually).

## Prerequisites

Python 3.9+ (this environment: 3.9.6) and the core dependencies:

```bash
python3 -m pip install -r requirements.txt
python3 -m pip install pytest streamlit
```

Note: `imdlib` 0.4.0 is not on PyPI; `imdlib` 0.1.21 was installed as a
best-effort, but it lacks `DataNotAvailableError` referenced by the IMD
client.

## Commands (run from repository root)

### 1. Run the end-to-end test suite (recommended first)

```bash
python3 -m pytest tests/e2e -v --junitxml=reports/integration/e2e_results.xml
```

Expected: stages 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12 pass; stage 4
xfailed (SPARQL bug) plus one xfailed dependency (imdlib version).

### 2. Run the full unit test suite

```bash
python3 -m pytest tests/ -q
```

Expected baseline: ~940 passed, 5 failed (imdlib version mismatches), 1
collection error (test_end_to_end_integration.py has an undefined
`ET_SERIES` — a test-file bug).

### 3. Run the demonstration experiment from the YAML config

```bash
python3 - <<'EOF'
from src.experiments.experiment_runner import (
    load_config_from_yaml, run_experiment_from_config,
)
config = load_config_from_yaml("configs/experiments/e2e_demo.yaml")
record = run_experiment_from_config(config)
print("Experiment:", record.experiment_id, record.experiment_name)
print("Scenarios:", len(record.scenario_results))
print("Optimisation results:", len(record.optimisation_results))
for s in record.scenario_results:
    print(f"  {s.scenario_id}: recharge={s.total_recharge_m3} m3, "
          f"storage={s.total_storage_m3} m3")
EOF
```

Expected outputs: experiment completes; 2 scenarios (baseline + intervention);
2 optimisation results (GA, RL); all results marked `is_simulated=True`,
`data_source="synthetic_test_fixture"`. Files written under
`data/generated/experiments/`.

### 4. Generate a report from a simulation run

```bash
python3 - <<'EOF'
from src.simulation.scenario import create_seasonal_scenario
from src.simulation.simulation_engine import (
    WaterHarvestingSimulationEngine, build_simulation_inputs,
)
from src.simulation.water_balance import SoilGroup
from src.reporting.report_generator import generate_report, ReportGenerator

inputs = build_simulation_inputs(
    rainfall_mm_per_step=[10.0, 20.0, 15.0, 0.0, 25.0, 8.0, 12.0],
    et_mm_per_step=[2.0, 3.0, 2.0, 1.0, 5.0, 1.5, 2.5],
    soil_group=SoilGroup.C, land_use="agricultural",
    catchment_area_m2=10000.0,
)
eng = WaterHarvestingSimulationEngine()
eng.add_check_dam(structure_id="cd_001", catchment_area_m2=10000.0,
                  dam_height_m=3.0)
scenario = create_seasonal_scenario(
    scenario_id="demo_sim", season_name="monsoon",
    start_date="2024-06-01", end_date="2024-06-07",
)
out = eng.run_simulation(scenario, inputs)
rep = generate_report(
    report_id="demo_rep", report_title="Demonstration report",
    simulation_output=out,
)
path = ReportGenerator(output_dir="reports").save_report(
    rep, filename="demo_rep.json"
)
print("Report saved:", path)
print("Sections:", len(rep.sections))
print("Storage m3 matches:", out.total_storage_m3)
EOF
```

Expected: a non-empty `reports/demo_rep.json` with 11 sections; report
simulation-config numbers equal the SimulationOutput values.

### 5. Render a geospatial map

```bash
python3 - <<'EOF'
from pathlib import Path
from shapely.geometry import Polygon
import geopandas as gpd
from src.visualization.geospatial_visualizer import (
    GeospatialVisualizer, LayerProvenance, LayerType,
)
poly = Polygon([(73.0, 26.0), (73.01, 26.0), (73.01, 26.01), (73.0, 26.01)])
gdf = gpd.GeoDataFrame({"name": ["area"], "value": [42.0]},
                       geometry=[poly], crs="EPSG:4326")
viz = GeospatialVisualizer(output_dir="data/outputs/visualization")
viz.add_layer("study_area", LayerType.VECTOR_POLYGON, gdf, "EPSG:4326",
              LayerProvenance.SIMULATED)
out = viz.render_map(filename="demo_map.png")
print("Map:", out, "size:", out.stat().st_size, "bytes")
EOF
```

Expected: non-empty `data/outputs/visualization/demo_map.png`.

### 6. Launch the dashboard

```bash
python3 -m streamlit run src/dashboard/app.py
```

Expected: Streamlit server at `http://localhost:8501`; all 12 pages load
without exceptions (overview, study_area, geographic_map, environmental_data,
structures, scenarios, simulation, ai_predictions, optimisation, comparison,
export, reporting). Press Ctrl+C to stop.

### 7. Run the dashboard integration test (no server needed)

```bash
python3 -m pytest tests/e2e/test_09_dashboard.py -v
```

Expected: 6 passed — app imports, 12 pages present, every page module has a
callable `render()`, and `AppTest` runs `app.py` without an exception.

## Known limits (do not treat as demonstrated capability)

- No genuine data; all outputs synthetic and marked `is_simulated=True`.
- Stage 4 SPARQL queries are broken; no semantic retrieval works.
- No AI model blocked by framework (TensorFlow/XGBoost installed); all 10 trainable on synthetic data only
- `src/gis/` and `src/reasoning/` are stubs.
- Dashboard values come from `st.session_state` (manual); there is no
  automatic propagation from simulation output to the UI.
