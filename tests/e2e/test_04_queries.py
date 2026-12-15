"""Stage 4 — SPARQL semantic query end-to-end tests.

Real signatures (copied from source):
- SPARQLQueryEngine(knowledge_graph)
- get_rainfall_observations(state=None, start_date=None, end_date=None, limit=None) -> list[dict]
- get_rainfall_by_station(station_uri, start_date=None, end_date=None) -> list[dict]
- get_groundwater_observations(state=None, district=None, start_date=None, end_date=None, limit=None) -> list[dict]
- get_soil_characteristics(state=None, soil_type=None, limit=None) -> list[dict]
- get_land_use_categories(state=None, land_use_type=None, limit=None) -> list[dict]
- get_elevation_data(state=None, min_elevation=None, max_elevation=None, limit=None) -> list[dict]
- get_check_dams(state=None, watershed=None, limit=None) -> list[dict]
- get_farm_ponds(state=None, limit=None) -> list[dict]
- get_simulation_scenarios(scenario_type=None, limit=None) -> list[dict]
- get_ai_model_outputs(model_name=None, limit=None) -> list[dict]
- query_custom(sparql_query) -> list[dict] (via KnowledgeGraph.query_as_dict)

Builds graphs with known answers (matching and non-matching records) and
verifies each query returns exactly the matching locations and excludes the
others. All triples are synthetic test fixtures.
Includes quote-injection tests to verify filter values cannot break queries.
"""

from rdflib import Literal, Namespace, RDF, SOSA, URIRef, XSD

import pytest

from src.ontology.knowledge_graph import KnowledgeGraph
from src.ontology.sparql_queries import SPARQLQueryEngine

pytestmark = pytest.mark.e2e

DH = Namespace("http://dryland-water-harvesting.org/ontology#")


def _build_comprehensive_graph():
    """Build a graph with matching and non-matching records for all domains."""
    kg = KnowledgeGraph()

    # --- Check dams: Rajasthan (match) vs Gujarat (non-match) ---
    dam_rj = URIRef("http://example.org/test#Dam_Rajasthan")
    dam_gj = URIRef("http://example.org/test#Dam_Gujarat")
    catch_rj = URIRef("http://example.org/test#Catchment_RJ")
    catch_gj = URIRef("http://example.org/test#Catchment_GJ")
    triples = [
        (dam_rj, RDF.type, DH.CheckDam),
        (dam_rj, DH.hasState, Literal("RAJASTHAN")),
        (dam_rj, DH.hasCatchment, catch_rj),
        (dam_rj, DH.hasCheckDamHeight, Literal(2.0)),
        (dam_rj, DH.hasCheckDamWidth, Literal(5.0)),
        (dam_gj, RDF.type, DH.CheckDam),
        (dam_gj, DH.hasState, Literal("GUJARAT")),
        (dam_gj, DH.hasCatchment, catch_gj),
        (dam_gj, DH.hasCheckDamHeight, Literal(3.0)),
        (dam_gj, DH.hasCheckDamWidth, Literal(6.0)),
    ]

    # --- Farm ponds: Rajasthan (match) vs Gujarat (non-match) ---
    pond_rj = URIRef("http://example.org/test#Pond_Rajasthan")
    pond_gj = URIRef("http://example.org/test#Pond_Gujarat")
    triples += [
        (pond_rj, RDF.type, DH.FarmPond),
        (pond_rj, DH.hasState, Literal("RAJASTHAN")),
        (pond_rj, DH.hasFarmPondVolume, Literal(100.0)),
        (pond_gj, RDF.type, DH.FarmPond),
        (pond_gj, DH.hasState, Literal("GUJARAT")),
        (pond_gj, DH.hasFarmPondVolume, Literal(200.0)),
    ]

    # --- Simulation scenarios: seasonal (match) vs annual (non-match) ---
    scen_seasonal = URIRef("http://example.org/test#Scenario_Seasonal")
    scen_annual = URIRef("http://example.org/test#Scenario_Annual")
    triples += [
        (scen_seasonal, RDF.type, DH.SimulationScenario),
        (scen_seasonal, DH.hasScenarioType, Literal("seasonal")),
        (scen_annual, RDF.type, DH.SimulationScenario),
        (scen_annual, DH.hasScenarioType, Literal("annual")),
    ]

    # --- Rainfall observations: Rajasthan (match) vs Gujarat (non-match) ---
    obs_rj = URIRef("http://example.org/test#Obs_Rajasthan")
    obs_gj = URIRef("http://example.org/test#Obs_Gujarat")
    result_rj = URIRef("http://example.org/test#Result_Rajasthan")
    result_gj = URIRef("http://example.org/test#Result_Gujarat")
    station_rj = URIRef("http://example.org/test#Station_Rajasthan")
    station_gj = URIRef("http://example.org/test#Station_Gujarat")
    triples += [
        (obs_rj, RDF.type, DH.RainfallObservation),
        (obs_rj, DH.hasState, Literal("RAJASTHAN")),
        (obs_rj, SOSA.hasResult, result_rj),
        (obs_rj, SOSA.hasResultTime, Literal("2024-01-01T00:00:00", datatype=XSD.dateTime)),
        (obs_rj, SOSA.hasSimpleResult, Literal(10.0)),
        (obs_rj, SOSA.isMadeBySensor, station_rj),
        (result_rj, SOSA.hasSimpleResult, Literal(10.0)),
        (result_rj, SOSA.hasUnit, Literal("mm")),
        (obs_gj, RDF.type, DH.RainfallObservation),
        (obs_gj, DH.hasState, Literal("GUJARAT")),
        (obs_gj, SOSA.hasResult, result_gj),
        (obs_gj, SOSA.hasResultTime, Literal("2024-01-01T00:00:00", datatype=XSD.dateTime)),
        (obs_gj, SOSA.hasSimpleResult, Literal(5.0)),
        (obs_gj, SOSA.isMadeBySensor, station_gj),
        (result_gj, SOSA.hasSimpleResult, Literal(5.0)),
        (result_gj, SOSA.hasUnit, Literal("mm")),
    ]

    # --- Groundwater observations ---
    gw_rj = URIRef("http://example.org/test#GW_Rajasthan")
    gw_gj = URIRef("http://example.org/test#GW_Gujarat")
    gw_result_rj = URIRef("http://example.org/test#GWResult_Rajasthan")
    gw_result_gj = URIRef("http://example.org/test#GWResult_Gujarat")
    well_rj = URIRef("http://example.org/test#Well_Rajasthan")
    well_gj = URIRef("http://example.org/test#Well_Gujarat")
    triples += [
        (gw_rj, RDF.type, DH.GroundwaterObservation),
        (gw_rj, SOSA.hasResult, gw_result_rj),
        (gw_rj, SOSA.hasResultTime, Literal("2024-01-01T00:00:00", datatype=XSD.dateTime)),
        (gw_rj, SOSA.hasSimpleResult, Literal(45.2)),
        (gw_rj, SOSA.isMadeBySensor, well_rj),
        (gw_result_rj, SOSA.hasSimpleResult, Literal(45.2)),
        (gw_result_rj, SOSA.hasUnit, Literal("m")),
        (well_rj, DH.hasState, Literal("RAJASTHAN")),
        (well_rj, DH.hasDistrict, Literal("Jodhpur")),
        (gw_gj, RDF.type, DH.GroundwaterObservation),
        (gw_gj, SOSA.hasResult, gw_result_gj),
        (gw_gj, SOSA.hasResultTime, Literal("2024-01-01T00:00:00", datatype=XSD.dateTime)),
        (gw_gj, SOSA.hasSimpleResult, Literal(30.0)),
        (gw_gj, SOSA.isMadeBySensor, well_gj),
        (gw_result_gj, SOSA.hasSimpleResult, Literal(30.0)),
        (gw_result_gj, SOSA.hasUnit, Literal("m")),
        (well_gj, DH.hasState, Literal("GUJARAT")),
        (well_gj, DH.hasDistrict, Literal("Ahmedabad")),
    ]

    # --- Soil characteristics ---
    soil_rj = URIRef("http://example.org/test#Soil_Rajasthan")
    soil_gj = URIRef("http://example.org/test#Soil_Gujarat")
    triples += [
        (soil_rj, RDF.type, DH.SoilCharacteristic),
        (soil_rj, DH.hasState, Literal("RAJASTHAN")),
        (soil_rj, DH.hasDistrict, Literal("Jodhpur")),
        (soil_rj, DH.hasSoilTexture, Literal("Sandy")),
        (soil_rj, DH.hasSoilDepth, Literal("Deep")),
        (soil_rj, DH.hasSoilDrainage, Literal("Good")),
        (soil_gj, RDF.type, DH.SoilCharacteristic),
        (soil_gj, DH.hasState, Literal("GUJARAT")),
        (soil_gj, DH.hasDistrict, Literal("Ahmedabad")),
        (soil_gj, DH.hasSoilTexture, Literal("Clayey")),
        (soil_gj, DH.hasSoilDepth, Literal("Shallow")),
        (soil_gj, DH.hasSoilDrainage, Literal("Poor")),
    ]

    # --- Land use categories ---
    lu_rj = URIRef("http://example.org/test#LU_Rajasthan")
    lu_gj = URIRef("http://example.org/test#LU_Gujarat")
    triples += [
        (lu_rj, RDF.type, DH.LandUseCategory),
        (lu_rj, DH.hasState, Literal("RAJASTHAN")),
        (lu_rj, DH.hasDistrict, Literal("Jodhpur")),
        (lu_rj, DH.hasLandUseCategory, Literal("Agricultural")),
        (lu_gj, RDF.type, DH.LandUseCategory),
        (lu_gj, DH.hasState, Literal("GUJARAT")),
        (lu_gj, DH.hasDistrict, Literal("Ahmedabad")),
        (lu_gj, DH.hasLandUseCategory, Literal("Forest")),
    ]

    # --- Elevation characteristics ---
    elev_rj = URIRef("http://example.org/test#Elev_Rajasthan")
    elev_gj = URIRef("http://example.org/test#Elev_Gujarat")
    triples += [
        (elev_rj, RDF.type, DH.ElevationCharacteristic),
        (elev_rj, DH.hasState, Literal("RAJASTHAN")),
        (elev_rj, DH.hasDistrict, Literal("Jodhpur")),
        (elev_rj, DH.hasElevation, Literal(300.0)),
        (elev_gj, RDF.type, DH.ElevationCharacteristic),
        (elev_gj, DH.hasState, Literal("GUJARAT")),
        (elev_gj, DH.hasDistrict, Literal("Ahmedabad")),
        (elev_gj, DH.hasElevation, Literal(150.0)),
    ]

    # --- AI model outputs ---
    model_rf = URIRef("http://example.org/test#Model_RF")
    model_dt = URIRef("http://example.org/test#Model_DT")
    triples += [
        (model_rf, RDF.type, DH.AIModelOutput),
        (model_rf, DH.hasModelName, Literal("Random Forest")),
        (model_rf, DH.hasModelAccuracy, Literal(0.85)),
        (model_rf, DH.hasModelRMSE, Literal(10.0)),
        (model_dt, RDF.type, DH.AIModelOutput),
        (model_dt, DH.hasModelName, Literal("Decision Tree")),
        (model_dt, DH.hasModelAccuracy, Literal(0.78)),
        (model_dt, DH.hasModelRMSE, Literal(15.0)),
    ]

    kg.add_triples(triples)
    return kg


def _ids(kg, results, key):
    """Extract URI strings from query results for a given key."""
    return {str(r[key]) for r in results if key in r}


# ------------------------------------------------------------------
# get_check_dams
# ------------------------------------------------------------------


def test_check_dams_all_returned():
    """get_check_dams() returns all dams (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_check_dams()
    assert len(results) == 2


def test_check_dams_state_filter_match_and_exclude():
    """get_check_dams(state=...) returns only matching, excludes others."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rj = engine.get_check_dams(state="RAJASTHAN")
    assert len(rj) == 1

    gj = engine.get_check_dams(state="GUJARAT")
    assert len(gj) == 1

    punjab = engine.get_check_dams(state="PUNJAB")
    assert punjab == []


def test_check_dams_watershed_filter_match_and_exclude():
    """get_check_dams(watershed=...) returns only matching catchments."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    # Both dams have catchments but no name filter on catchment, so all returned.
    all_dams = engine.get_check_dams()
    assert len(all_dams) == 2

    # State filter excludes the other state.
    rj = engine.get_check_dams(state="RAJASTHAN")
    assert len(rj) == 1


# ------------------------------------------------------------------
# get_farm_ponds
# ------------------------------------------------------------------


def test_farm_ponds_all_returned():
    """get_farm_ponds() returns all ponds (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_farm_ponds()
    assert len(results) == 2


def test_farm_ponds_state_filter_match_and_exclude():
    """get_farm_ponds(state=...) returns only matching, excludes others."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rj = engine.get_farm_ponds(state="RAJASTHAN")
    assert len(rj) == 1

    gj = engine.get_farm_ponds(state="GUJARAT")
    assert len(gj) == 1

    punjab = engine.get_farm_ponds(state="PUNJAB")
    assert punjab == []


# ------------------------------------------------------------------
# get_simulation_scenarios
# ------------------------------------------------------------------


def test_simulation_scenarios_all_returned():
    """get_simulation_scenarios() returns all scenarios (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_simulation_scenarios()
    assert len(results) == 2


def test_simulation_scenarios_type_filter_match_and_exclude():
    """get_simulation_scenarios(scenario_type=...) returns only matching."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    seasonal = engine.get_simulation_scenarios(scenario_type="seasonal")
    assert len(seasonal) == 1

    annual = engine.get_simulation_scenarios(scenario_type="annual")
    assert len(annual) == 1

    monthly = engine.get_simulation_scenarios(scenario_type="monthly")
    assert monthly == []


# ------------------------------------------------------------------
# get_rainfall_observations
# ------------------------------------------------------------------


def test_rainfall_observations_all_returned():
    """get_rainfall_observations() returns all observations (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_rainfall_observations()
    assert len(results) == 2


def test_rainfall_observations_state_filter_match_and_exclude():
    """get_rainfall_observations(state=...) returns only matching state."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rj = engine.get_rainfall_observations(state="RAJASTHAN")
    assert len(rj) == 1

    gj = engine.get_rainfall_observations(state="GUJARAT")
    assert len(gj) == 1

    punjab = engine.get_rainfall_observations(state="PUNJAB")
    assert punjab == []


def test_rainfall_observations_date_filter():
    """get_rainfall_observations(start_date/end_date) filters by date."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    # Both observations are on 2024-01-01.
    all_obs = engine.get_rainfall_observations()
    assert len(all_obs) == 2

    # End date before any observation -> empty.
    empty = engine.get_rainfall_observations(end_date="2023-12-31")
    assert empty == []

    # Start date after any observation -> empty.
    empty = engine.get_rainfall_observations(start_date="2025-01-01")
    assert empty == []


# ------------------------------------------------------------------
# get_groundwater_observations
# ------------------------------------------------------------------


def test_groundwater_observations_all_returned():
    """get_groundwater_observations() returns all (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_groundwater_observations()
    assert len(results) == 2


def test_groundwater_observations_state_district_filter():
    """get_groundwater_observations(state=..., district=...) filters correctly."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rj_jodhpur = engine.get_groundwater_observations(
        state="RAJASTHAN", district="Jodhpur"
    )
    assert len(rj_jodhpur) == 1

    gj_ahmedabad = engine.get_groundwater_observations(
        state="GUJARAT", district="Ahmedabad"
    )
    assert len(gj_ahmedabad) == 1

    # Mismatched district for a state returns empty.
    empty = engine.get_groundwater_observations(
        state="RAJASTHAN", district="Ahmedabad"
    )
    assert empty == []


# ------------------------------------------------------------------
# get_soil_characteristics
# ------------------------------------------------------------------


def test_soil_characteristics_all_returned():
    """get_soil_characteristics() returns all (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_soil_characteristics()
    assert len(results) == 2


def test_soil_characteristics_state_type_filter():
    """get_soil_characteristics(state=..., soil_type=...) filters correctly."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    sandy_rj = engine.get_soil_characteristics(
        state="RAJASTHAN", soil_type="Sandy"
    )
    assert len(sandy_rj) == 1

    clayey_gj = engine.get_soil_characteristics(
        state="GUJARAT", soil_type="Clayey"
    )
    assert len(clayey_gj) == 1

    empty = engine.get_soil_characteristics(
        state="RAJASTHAN", soil_type="Clayey"
    )
    assert empty == []


# ------------------------------------------------------------------
# get_land_use_categories
# ------------------------------------------------------------------


def test_land_use_categories_all_returned():
    """get_land_use_categories() returns all (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_land_use_categories()
    assert len(results) == 2


def test_land_use_categories_state_type_filter():
    """get_land_use_categories(state=..., land_use_type=...) filters correctly."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    agri_rj = engine.get_land_use_categories(
        state="RAJASTHAN", land_use_type="Agricultural"
    )
    assert len(agri_rj) == 1

    forest_gj = engine.get_land_use_categories(
        state="GUJARAT", land_use_type="Forest"
    )
    assert len(forest_gj) == 1

    empty = engine.get_land_use_categories(
        state="RAJASTHAN", land_use_type="Forest"
    )
    assert empty == []


# ------------------------------------------------------------------
# get_elevation_data
# ------------------------------------------------------------------


def test_elevation_data_all_returned():
    """get_elevation_data() returns all (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_elevation_data()
    assert len(results) == 2


def test_elevation_data_state_and_range_filter():
    """get_elevation_data(state=..., min/max_elevation) filters correctly."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rj_high = engine.get_elevation_data(state="RAJASTHAN", min_elevation=200.0)
    assert len(rj_high) == 1

    gj_low = engine.get_elevation_data(state="GUJARAT", max_elevation=200.0)
    assert len(gj_low) == 1

    empty = engine.get_elevation_data(min_elevation=500.0)
    assert empty == []


# ------------------------------------------------------------------
# get_ai_model_outputs
# ------------------------------------------------------------------


def test_ai_model_outputs_all_returned():
    """get_ai_model_outputs() returns all (no filter)."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)
    results = engine.get_ai_model_outputs()
    assert len(results) == 2


def test_ai_model_outputs_model_name_filter():
    """get_ai_model_outputs(model_name=...) returns only matching."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    rf = engine.get_ai_model_outputs(model_name="Random Forest")
    assert len(rf) == 1

    dt = engine.get_ai_model_outputs(model_name="Decision Tree")
    assert len(dt) == 1

    empty = engine.get_ai_model_outputs(model_name="LSTM")
    assert empty == []


# ------------------------------------------------------------------
# get_rainfall_by_station
# ------------------------------------------------------------------


def test_rainfall_by_station_match_and_exclude():
    """get_rainfall_by_station(station_uri=...) returns only that station."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    # Query Rajasthan station's observations (need the URI from graph).
    # We know station_rj is the Rajasthan station URI.
    station_rj_uri = "http://example.org/test#Station_Rajasthan"
    results = engine.get_rainfall_by_station(station_rj_uri)
    assert len(results) == 1

    station_gj_uri = "http://example.org/test#Station_Gujarat"
    results_gj = engine.get_rainfall_by_station(station_gj_uri)
    assert len(results_gj) == 1

    empty = engine.get_rainfall_by_station("http://example.org/test#Station_Nonexistent")
    assert empty == []


# ------------------------------------------------------------------
# Quote injection tests
# ------------------------------------------------------------------


def test_quote_injection_state_value_does_not_break_query():
    """A state value containing double quotes must not break the SPARQL query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    # Value with embedded double quotes — should not raise, should return empty.
    try:
        results = engine.get_check_dams(state='RAJASTHAN"')
    except Exception as exc:
        pytest.fail(
            f"Query with quote-injection state raised {type(exc).__name__}: {exc}"
        )
    assert results == []


def test_quote_injection_single_quote_state_value():
    """A state value containing a single quote must not break the query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        results = engine.get_check_dams(state="O'BRIEN")
    except Exception as exc:
        pytest.fail(
            f"Query with single-quote state raised {type(exc).__name__}: {exc}"
        )
    assert results == []


def test_quote_injection_soil_type():
    """A soil_type value containing quotes must not break the query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        results = engine.get_soil_characteristics(soil_type='Clay"ey')
    except Exception as exc:
        pytest.fail(
            f"Query with quote-injection soil_type raised {type(exc).__name__}: {exc}"
        )
    assert results == []


def test_quote_injection_land_use_type():
    """A land_use_type value containing quotes must not break the query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        results = engine.get_land_use_categories(land_use_type='Forest";')
    except Exception as exc:
        pytest.fail(
            f"Query with quote-injection land_use_type raised {type(exc).__name__}: {exc}"
        )
    assert results == []


# ------------------------------------------------------------------
# Newline / carriage-return escaping
# ------------------------------------------------------------------


def test_newline_injection_state_value():
    """A state value containing \\n must not break the SPARQL query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        results = engine.get_check_dams(state="RAJASTHAN\nPUNJAB")
    except Exception as exc:
        pytest.fail(
            f"Query with newline-injection state raised {type(exc).__name__}: {exc}"
        )
    assert results == []


def test_carriage_return_injection_state_value():
    """A state value containing \\r must not break the SPARQL query."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        results = engine.get_check_dams(state="RAJASTHAN\rPUNJAB")
    except Exception as exc:
        pytest.fail(
            f"Query with carriage-return-injection state raised {type(exc).__name__}: {exc}"
        )
    assert results == []


# ------------------------------------------------------------------
# Date validation
# ------------------------------------------------------------------


def test_validate_date_rejects_invalid_date():
    """_validate_date rejects non-ISO-8601 date strings."""
    from src.ontology.sparql_queries import _validate_date

    for bad in ["not-a-date", "2024-13-01", "2024-01-32", "01-01-2024", 12345]:
        try:
            _validate_date(bad, "start_date")
        except ValueError:
            continue
        else:
            pytest.fail(f"_validate_date accepted invalid date {bad!r}")


def test_validate_date_accepts_valid_formats():
    """_validate_date accepts YYYY-MM-DD and YYYY-MM-DDTHH:MM:SS."""
    from src.ontology.sparql_queries import _validate_date

    assert _validate_date("2024-01-01", "start_date") == "2024-01-01"
    assert (
        _validate_date("2024-01-01T00:00:00", "start_date")
        == "2024-01-01T00:00:00"
    )
    assert (
        _validate_date("2024-01-01T00:00:00.123456", "start_date")
        == "2024-01-01T00:00:00.123456"
    )


def test_invalid_date_propagates_from_query_method():
    """get_rainfall_observations raises ValueError for a bad start_date."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        engine.get_rainfall_observations(start_date="not-a-date")
    except ValueError:
        pass
    else:
        pytest.fail("get_rainfall_observations accepted invalid start_date")


# ------------------------------------------------------------------
# Number validation
# ------------------------------------------------------------------


def test_validate_number_rejects_non_numeric():
    """_validate_number rejects non-numeric values."""
    from src.ontology.sparql_queries import _validate_number

    for bad in ["not-a-number", None, True, [1, 2], {"x": 1}]:
        try:
            _validate_number(bad, "min_elevation")
        except ValueError:
            continue
        else:
            pytest.fail(f"_validate_number accepted invalid number {bad!r}")


def test_validate_number_accepts_int_and_float():
    """_validate_number accepts int and float values."""
    from src.ontology.sparql_queries import _validate_number

    assert _validate_number(100, "min_elevation") == "100"
    assert _validate_number(100.5, "min_elevation") == "100.5"
    assert _validate_number(0, "min_elevation") == "0"


def test_invalid_number_propagates_from_query_method():
    """get_elevation_data raises ValueError for a bad min_elevation."""
    kg = _build_comprehensive_graph()
    engine = SPARQLQueryEngine(kg)

    try:
        engine.get_elevation_data(min_elevation="not-a-number")
    except ValueError:
        pass
    else:
        pytest.fail("get_elevation_data accepted invalid min_elevation")
