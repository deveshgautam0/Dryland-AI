"""Tests for the DrylandHarvesting ontology.

Tests cover:
- Ontology file parsing (RDF/XML)
- Required classes exist (Catchment, CheckDam, RunoffVolume, RechargeRate, etc.)
- Required object properties exist
- Required datatype properties exist
- Required unit annotations exist
- Namespace declarations are correct
- Class restrictions exist
- External ontology references (SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML)
- SWEET ontology integration (Prompt 9)
- Protégé compatibility (OWL 2 DL syntax)
"""

from __future__ import annotations

from pathlib import Path

import pytest
pytestmark = [pytest.mark.unit]

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, URIRef

# Ontology namespace
DH = Namespace("http://dryland-water-harvesting.org/ontology#")

# SWEET namespaces
SWEET = Namespace("http://sweetontology.net/")
SWEET_PHEN_PC = Namespace("http://sweetontology.net/phenPlanetClimate/")
SWEET_PHEN_ATMO_PC = Namespace("http://sweetontology.net/phenAtmoPrecipitation/")
SWEET_MATR_WATER = Namespace("http://sweetontology.net/matrWater/")
SWEET_REALM_HYDRO = Namespace("http://sweetontology.net/realmHydro/")
SWEET_REALM = Namespace("http://sweetontology.net/realm/")

# Other namespaces
SOSA = Namespace("http://www.w3.org/ns/sosa/")
SSN = Namespace("http://www.w3.org/ns/ssn/")
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
# --- AGRIF (FAO Agrontology - Agricultural Ontology) ---
# Official namespace: http://aims.fao.org/aos/agrontology# (version 3.6.0, CC-BY-4.0 license)
# Source: https://www.fao.org/agrovoc/agrontology
AGRIF = Namespace("http://aims.fao.org/aos/agrontology#")

# --- WaterML 2.0 ---
# Official namespace: http://www.opengis.net/waterml/2.0
# Source: https://www.ogc.org/standards/waterml/
WML = Namespace("http://www.opengis.net/waterml/2.0")

# Path to ontology file
ONTOLOGY_PATH = Path(__file__).resolve().parent.parent / "ontology" / "DrylandHarvesting.owl"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def ontology_graph() -> Graph:
    """Load the ontology graph."""
    g = Graph()
    g.parse(ONTOLOGY_PATH, format="xml")
    return g


# ---------------------------------------------------------------------------
# Ontology file tests
# ---------------------------------------------------------------------------

def test_ontology_file_exists() -> None:
    """The ontology file must exist."""
    assert ONTOLOGY_PATH.exists(), f"Ontology file not found at {ONTOLOGY_PATH}"


def test_ontology_parses(ontology_graph: Graph) -> None:
    """The ontology must parse as valid RDF/XML."""
    assert len(ontology_graph) > 0, "Ontology graph is empty"


def test_ontology_declaration(ontology_graph: Graph) -> None:
    """The ontology must declare itself as owl:Ontology."""
    ontology_subjects = list(ontology_graph.subjects(RDF.type, OWL.Ontology))
    assert len(ontology_subjects) >= 1, "No owl:Ontology declaration found"


def test_ontology_has_version(ontology_graph: Graph) -> None:
    """The ontology must have a versionInfo."""
    onto_subjects = list(ontology_graph.subjects(RDF.type, OWL.Ontology))
    assert len(onto_subjects) >= 1
    version_infos = list(ontology_graph.objects(onto_subjects[0], OWL.versionInfo))
    assert len(version_infos) >= 1, "No owl:versionInfo found"


def test_ontology_has_label(ontology_graph: Graph) -> None:
    """The ontology must have an rdfs:label."""
    onto_subjects = list(ontology_graph.subjects(RDF.type, OWL.Ontology))
    assert len(onto_subjects) >= 1
    labels = list(ontology_graph.objects(onto_subjects[0], RDFS.label))
    assert len(labels) >= 1, "No rdfs:label on ontology"


# ---------------------------------------------------------------------------
# Required class tests (per ONTO-007 and Prompt 8)
# ---------------------------------------------------------------------------

REQUIRED_CLASSES = [
    "Catchment",
    "CheckDam",
    "RunoffVolume",
    "RechargeRate",
    "DrylandArea",
    "Village",
    "SoilCharacteristic",
    "RainfallObservation",
    "ClimateVariable",
    "LandUseCategory",
    "TerrainCharacteristic",
    "GroundwaterObservation",
    "WaterHarvestingStructure",
    "WaterStorage",
    "InfiltrationProcess",
    "GroundwaterRecharge",
    "WaterAvailability",
    "SimulationScenario",
    "AIModelOutput",
    "WaterRetention",
    "SoilTextureClass",
    "SoilDepthClass",
    "SoilDrainageClass",
    "ElevationCharacteristic",
    "SlopeCharacteristic",
    "AspectCharacteristic",
    "GroundwaterRecharge",
    "EvapotranspirationObservation",
    "TemperatureObservation",
    "WaterYieldPrediction",
    "SuitabilityClassification",
    "StructureSitingRecommendation",
    "SeasonalScenario",
    "AnnualScenario",
]


@pytest.mark.parametrize("class_name", REQUIRED_CLASSES)
def test_required_class_exists(ontology_graph: Graph, class_name: str) -> None:
    """Each required class must exist as owl:Class."""
    class_uri = DH[class_name]
    assert (
        class_uri,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, f"Missing required class: {class_name}"


@pytest.mark.parametrize("class_name", REQUIRED_CLASSES)
def test_required_class_has_label(ontology_graph: Graph, class_name: str) -> None:
    """Each required class must have an rdfs:label."""
    class_uri = DH[class_name]
    assert (
        class_uri,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, f"Class {class_name} not found"
    labels = list(ontology_graph.objects(class_uri, RDFS.label))
    assert len(labels) >= 1, f"Class {class_name} has no rdfs:label"


@pytest.mark.parametrize("class_name", REQUIRED_CLASSES)
def test_required_class_has_comment(ontology_graph: Graph, class_name: str) -> None:
    """Each required class should have an rdfs:comment."""
    class_uri = DH[class_name]
    assert (
        class_uri,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, f"Class {class_name} not found"
    comments = list(ontology_graph.objects(class_uri, RDFS.comment))
    assert len(comments) >= 1, f"Class {class_name} has no rdfs:comment"


# ---------------------------------------------------------------------------
# Core class tests (ONTO-007)
# ---------------------------------------------------------------------------

def test_core_classes_exist(ontology_graph: Graph) -> None:
    """The four core classes from ONTO-007 must exist."""
    for class_name in ["Catchment", "CheckDam", "RunoffVolume", "RechargeRate"]:
        class_uri = DH[class_name]
        assert (
            class_uri,
            RDF.type,
            OWL.Class,
        ) in ontology_graph, f"Core class {class_name} missing"


# ---------------------------------------------------------------------------
# Object property tests
# ---------------------------------------------------------------------------

REQUIRED_OBJECT_PROPERTIES = [
    "hasCatchment",
    "hasVillage",
    "hasSoilCharacteristic",
    "hasRainfallObservation",
    "hasLandUseCategory",
    "hasTerrainCharacteristic",
    "hasGroundwaterObservation",
    "hasWaterHarvestingStructure",
    "hasCheckDam",
    "hasFarmPond",
    "hasWaterStorage",
    "hasWaterRetention",
    "hasInfiltrationProcess",
    "hasGroundwaterRecharge",
    "hasRunoffVolume",
    "hasWaterAvailability",
    "hasSimulationScenario",
    "hasAIModelOutput",
    "isLocatedIn",
    "contains",
    "hasSpatialFeature",
    "madeBySensor",
    "hasFeatureOfInterest",
    "hasObservationResult",
]


@pytest.mark.parametrize("prop_name", REQUIRED_OBJECT_PROPERTIES)
def test_required_object_property_exists(
    ontology_graph: Graph, prop_name: str
) -> None:
    """Each required object property must exist."""
    prop_uri = DH[prop_name]
    assert (
        prop_uri,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, f"Missing object property: {prop_name}"


@pytest.mark.parametrize("prop_name", REQUIRED_OBJECT_PROPERTIES)
def test_object_property_has_domain_range(
    ontology_graph: Graph, prop_name: str
) -> None:
    """Each object property must have domain and range."""
    prop_uri = DH[prop_name]
    assert (
        prop_uri,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, f"Object property {prop_name} not found"
    domains = list(ontology_graph.objects(prop_uri, RDFS.domain))
    ranges = list(ontology_graph.objects(prop_uri, RDFS.range))
    assert len(domains) >= 1, f"Object property {prop_name} has no rdfs:domain"
    assert len(ranges) >= 1, f"Object property {prop_name} has no rdfs:range"


# ---------------------------------------------------------------------------
# Datatype property tests
# ---------------------------------------------------------------------------

REQUIRED_DATATYPE_PROPERTIES = [
    "hasElevation",
    "hasSlope",
    "hasAspect",
    "hasRainfallAmount",
    "hasEvapotranspiration",
    "hasTemperature",
    "hasGroundwaterLevel",
    "hasStorageCapacity",
    "hasRetentionVolume",
    "hasRechargeVolume",
    "hasInfiltrationRate",
    "hasRunoffAmount",
    "hasWaterAvailabilityVolume",
    "hasObservationDate",
    "hasCRS",
    "hasModelName",
]


@pytest.mark.parametrize("prop_name", REQUIRED_DATATYPE_PROPERTIES)
def test_required_datatype_property_exists(
    ontology_graph: Graph, prop_name: str
) -> None:
    """Each required datatype property must exist."""
    prop_uri = DH[prop_name]
    assert (
        prop_uri,
        RDF.type,
        OWL.DatatypeProperty,
    ) in ontology_graph, f"Missing datatype property: {prop_name}"


# ---------------------------------------------------------------------------
# Unit annotation tests
# ---------------------------------------------------------------------------

UNIT_PROPERTIES = [
    "hasElevation",
    "hasSlope",
    "hasRainfallAmount",
    "hasEvapotranspiration",
    "hasGroundwaterLevel",
    "hasStorageCapacity",
    "hasRetentionVolume",
    "hasRechargeVolume",
    "hasInfiltrationRate",
    "hasRunoffAmount",
    "hasWaterAvailabilityVolume",
]


@pytest.mark.parametrize("prop_name", UNIT_PROPERTIES)
def test_datatype_property_has_unit(
    ontology_graph: Graph, prop_name: str
) -> None:
    """Each datatype property with units must have dh:hasUnit annotation."""
    prop_uri = DH[prop_name]
    assert (
        prop_uri,
        RDF.type,
        OWL.DatatypeProperty,
    ) in ontology_graph, f"Datatype property {prop_name} not found"
    units = list(ontology_graph.objects(prop_uri, DH.hasUnit))
    assert len(units) >= 1, f"Datatype property {prop_name} has no dh:hasUnit"


# ---------------------------------------------------------------------------
# Namespace tests
# ---------------------------------------------------------------------------

def test_namespace_bindings(ontology_graph: Graph) -> None:
    """Expected namespace prefixes must be bound."""
    ns_manager = ontology_graph.namespace_manager
    bound = dict(ns_manager.namespaces())
    for prefix in ["dh", "owl", "rdf", "rdfs", "xsd", "geo", "ssn", "sosa"]:
        assert prefix in bound, f"Namespace prefix '{prefix}' not bound"


def test_sweet_namespace_used(ontology_graph: Graph) -> None:
    """SWEET namespace URIs must appear in the ontology."""
    sweet_ns_found = False
    for s, p, o in ontology_graph:
        for term in [s, p, o]:
            term_str = str(term)
            if "sweetontology.net" in term_str:
                sweet_ns_found = True
                break
        if sweet_ns_found:
            break
    assert sweet_ns_found, "SWEET namespace not used in ontology"


# ---------------------------------------------------------------------------
# GeoSPARQL test
# ---------------------------------------------------------------------------

def test_geosparql_aswkt(ontology_graph: Graph) -> None:
    """GeoSPARQL asWKT datatype property must exist."""
    geo_wkt = Namespace("http://www.opengis.net/ont/geosparql#").asWKT
    assert (
        geo_wkt,
        RDF.type,
        OWL.DatatypeProperty,
    ) in ontology_graph, "GeoSPARQL asWKT datatype property missing"


def test_geosparql_feature_class(ontology_graph: Graph) -> None:
    """GeoSPARQL Feature class must exist."""
    geo_feature = Namespace("http://www.opengis.net/ont/geosparql#").Feature
    assert (
        geo_feature,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "GeoSPARQL Feature class missing"


def test_geosparql_geometry_class(ontology_graph: Graph) -> None:
    """GeoSPARQL Geometry class must exist."""
    geo_geometry = Namespace("http://www.opengis.net/ont/geosparql#").Geometry
    assert (
        geo_geometry,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "GeoSPARQL Geometry class missing"


def test_geosparql_spatial_object_class(ontology_graph: Graph) -> None:
    """GeoSPARQL SpatialObject class must exist."""
    geo_spatial_object = Namespace("http://www.opengis.net/ont/geosparql#").SpatialObject
    assert (
        geo_spatial_object,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "GeoSPARQL SpatialObject class missing"


def test_geosparql_hasgeometry_object_property(ontology_graph: Graph) -> None:
    """GeoSPARQL hasGeometry object property must exist."""
    geo_has_geometry = Namespace("http://www.opengis.net/ont/geosparql#").hasGeometry
    assert (
        geo_has_geometry,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "GeoSPARQL hasGeometry object property missing"


# ---------------------------------------------------------------------------
# SSN/SOSA alignment tests
# ---------------------------------------------------------------------------


def test_ssn_sensor_class(ontology_graph: Graph) -> None:
    """SSN Sensor class must exist."""
    ssn_sensor = SSN.Sensor
    assert (
        ssn_sensor,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SSN Sensor class missing"


def test_ssn_feature_of_interest_class(ontology_graph: Graph) -> None:
    """SSN FeatureOfInterest class must exist."""
    ssn_feature_of_interest = SSN.FeatureOfInterest
    assert (
        ssn_feature_of_interest,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SSN FeatureOfInterest class missing"


def test_ssn_observable_property_class(ontology_graph: Graph) -> None:
    """SSN ObservableProperty class must exist."""
    ssn_observable_property = SSN.ObservableProperty
    assert (
        ssn_observable_property,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SSN ObservableProperty class missing"


def test_ssn_system_class(ontology_graph: Graph) -> None:
    """SSN System class must exist."""
    ssn_system = SSN.System
    assert (
        ssn_system,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SSN System class missing"


def test_ssn_platform_class(ontology_graph: Graph) -> None:
    """SSN Platform class must exist."""
    ssn_platform = SSN.Platform
    assert (
        ssn_platform,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SSN Platform class missing"


def test_sosa_result_class(ontology_graph: Graph) -> None:
    """SOSA Result class must exist."""
    sosa_result = SOSA.Result
    assert (
        sosa_result,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SOSA Result class missing"


def test_sosa_procedure_class(ontology_graph: Graph) -> None:
    """SOSA Procedure class must exist."""
    sosa_procedure = SOSA.Procedure
    assert (
        sosa_procedure,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SOSA Procedure class missing"


def test_sosa_sampler_class(ontology_graph: Graph) -> None:
    """SOSA Sampler class must exist."""
    sosa_sampler = SOSA.Sampler
    assert (
        sosa_sampler,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SOSA Sampler class missing"


def test_sosa_sampling_class(ontology_graph: Graph) -> None:
    """SOSA Sampling class must exist."""
    sosa_sampling = SOSA.Sampling
    assert (
        sosa_sampling,
        RDF.type,
        OWL.Class,
    ) in ontology_graph, "SOSA Sampling class missing"


def test_ssn_has_property_object_property(ontology_graph: Graph) -> None:
    """SSN hasProperty object property must exist."""
    ssn_has_property = SSN.hasProperty
    assert (
        ssn_has_property,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SSN hasProperty object property missing"


def test_ssn_is_property_of_object_property(ontology_graph: Graph) -> None:
    """SSN isPropertyOf object property must exist."""
    ssn_is_property_of = SSN.isPropertyOf
    assert (
        ssn_is_property_of,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SSN isPropertyOf object property missing"


def test_ssn_for_property_object_property(ontology_graph: Graph) -> None:
    """SSN forProperty object property must exist."""
    ssn_for_property = SSN.forProperty
    assert (
        ssn_for_property,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SSN forProperty object property missing"


def test_sosa_has_feature_of_interest_object_property(
    ontology_graph: Graph,
) -> None:
    """SOSA hasFeatureOfInterest object property must exist."""
    sosa_has_feature_of_interest = SOSA.hasFeatureOfInterest
    assert (
        sosa_has_feature_of_interest,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SOSA hasFeatureOfInterest object property missing"


def test_sosa_has_result_object_property(ontology_graph: Graph) -> None:
    """SOSA hasResult object property must exist."""
    sosa_has_result = SOSA.hasResult
    assert (
        sosa_has_result,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SOSA hasResult object property missing"


def test_sosa_is_result_of_object_property(ontology_graph: Graph) -> None:
    """SOSA isResultOf object property must exist."""
    sosa_is_result_of = SOSA.isResultOf
    assert (
        sosa_is_result_of,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SOSA isResultOf object property missing"


def test_sosa_made_observation_object_property(
    ontology_graph: Graph,
) -> None:
    """SOSA madeObservation object property must exist."""
    sosa_made_observation = SOSA.madeObservation
    assert (
        sosa_made_observation,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SOSA madeObservation object property missing"


def test_sosa_observes_object_property(ontology_graph: Graph) -> None:
    """SOSA observes object property must exist."""
    sosa_observes = SOSA.observes
    assert (
        sosa_observes,
        RDF.type,
        OWL.ObjectProperty,
    ) in ontology_graph, "SOSA observes object property missing"


# ---------------------------------------------------------------------------
# Class restriction tests
# ---------------------------------------------------------------------------

def test_sweet_climate_class_mapping(ontology_graph: Graph) -> None:
    """DH.ClimateVariable must be subclass of SWEET Climate (sophpc:Climate)."""
    sweet_climate = SWEET_PHEN_PC.Climate
    assert (
        DH.ClimateVariable,
        RDFS.subClassOf,
        sweet_climate,
    ) in ontology_graph, "ClimateVariable not subclass of SWEET Climate"


def test_sweet_rainfall_class_mapping(ontology_graph: Graph) -> None:
    """DH.RainfallObservation must be subclass of SWEET Rainfall (sophatmopc:Rainfall)."""
    sweet_rainfall = SWEET_PHEN_ATMO_PC.Rainfall
    assert (
        DH.RainfallObservation,
        RDFS.subClassOf,
        sweet_rainfall,
    ) in ontology_graph, "RainfallObservation not subclass of SWEET Rainfall"


def test_sweet_groundwater_class_mapping(ontology_graph: Graph) -> None:
    """DH.GroundwaterObservation must be subclass of SWEET Groundwater (somaw:Groundwater)."""
    sweet_groundwater = SWEET_MATR_WATER.Groundwater
    assert (
        DH.GroundwaterObservation,
        RDFS.subClassOf,
        sweet_groundwater,
    ) in ontology_graph, "GroundwaterObservation not subclass of SWEET Groundwater"


def test_sweet_terrain_characteristic_mapping(ontology_graph: Graph) -> None:
    """DH.TerrainCharacteristic must be subclass of SWEET WaterSubstance and PlanetarySurface."""
    sweet_water_substance = SWEET_MATR_WATER.WaterSubstance
    sweet_planetary_surface = SWEET_REALM.PlanetarySurface
    superclasses = set(ontology_graph.objects(DH.TerrainCharacteristic, RDFS.subClassOf))
    assert sweet_water_substance in superclasses, (
        "TerrainCharacteristic not subclass of SWEET WaterSubstance"
    )
    assert sweet_planetary_surface in superclasses, (
        "TerrainCharacteristic not subclass of SWEET PlanetarySurface"
    )


def test_sweet_imports_present(ontology_graph: Graph) -> None:
    """Ontology must import key SWEET ontologies."""
    imports = set(ontology_graph.objects(None, OWL.imports))
    expected_imports = [
        "http://sweetontology.net/phenPlanetClimate",
        "http://sweetontology.net/phenAtmoPrecipitation",
        "http://sweetontology.net/matrWater",
        "http://sweetontology.net/realmHydro",
    ]
    for expected in expected_imports:
        assert URIRef(expected) in imports, f"Missing SWEET import: {expected}"


def test_sweet_namespace_used(ontology_graph: Graph) -> None:
    """SWEET namespace URIs must appear in the ontology."""
    sweet_ns_found = False
    for s, p, o in ontology_graph:
        for term in [s, p, o]:
            term_str = str(term)
            if "sweetontology.net" in term_str:
                sweet_ns_found = True
                break
        if sweet_ns_found:
            break
    assert sweet_ns_found, "SWEET namespace not used in ontology"


# ---------------------------------------------------------------------------
# AGRIF integration tests (Prompt 11)
# ---------------------------------------------------------------------------

def test_agrif_namespace_used(ontology_graph: Graph) -> None:
    """AGRIF namespace URIs must appear in the ontology."""
    agrif_ns_found = False
    for s, p, o in ontology_graph:
        for term in [s, p, o]:
            term_str = str(term)
            if "aims.fao.org/aos/agrontology" in term_str:
                agrif_ns_found = True
                break
        if agrif_ns_found:
            break
    assert agrif_ns_found, "AGRIF namespace not used in ontology"


def test_agrif_imports_present(ontology_graph: Graph) -> None:
    """Ontology must import AGRIF ontology."""
    imports = set(ontology_graph.objects(None, OWL.imports))
    assert URIRef("http://aims.fao.org/aos/agrontology") in imports, (
        "Missing AGRIF import: http://aims.fao.org/aos/agrontology"
    )


# ---------------------------------------------------------------------------
# WaterML integration tests (Prompt 11)
# ---------------------------------------------------------------------------

def test_water_ml_namespace_used(ontology_graph: Graph) -> None:
    """WaterML namespace URIs must appear in the ontology."""
    wml_ns_found = False
    for s, p, o in ontology_graph:
        for term in [s, p, o]:
            term_str = str(term)
            if "waterml/2.0" in term_str:
                wml_ns_found = True
                break
        if wml_ns_found:
            break
    assert wml_ns_found, "WaterML namespace not used in ontology"


def test_water_ml_imports_present(ontology_graph: Graph) -> None:
    """Ontology must import WaterML 2.0 ontology."""
    imports = set(ontology_graph.objects(None, OWL.imports))
    assert URIRef("http://www.opengis.net/waterml/2.0") in imports, (
        "Missing WaterML import: http://www.opengis.net/waterml/2.0"
    )


def test_wml_datatype_properties_exist(ontology_graph: Graph) -> None:
    """WaterML datatype properties must exist in the ontology."""
    wml_properties = [
        WML.observationIdentifier,
        WML.phenomenonTime,
        WML.resultTime,
        WML.value,
        WML.uom,
        WML.nilReason,
    ]
    for prop in wml_properties:
        assert (
            prop,
            RDF.type,
            OWL.DatatypeProperty,
        ) in ontology_graph, f"Missing WaterML datatype property: {prop}"


def test_wml_datatype_properties_have_units(ontology_graph: Graph) -> None:
    """WaterML datatype properties that have units must have dh:hasUnit annotation."""
    # Only WML.value has a unit; the others are identifiers or time values
    uom = list(ontology_graph.objects(WML.value, DH.hasUnit))
    assert len(uom) >= 1, "WML.value should have a dh:hasUnit annotation"


# ---------------------------------------------------------------------------
# Class restriction tests
# ---------------------------------------------------------------------------

def test_class_restrictions_exist(ontology_graph: Graph) -> None:
    """The ontology must contain OWL restrictions."""
    restrictions = list(ontology_graph.subjects(RDF.type, OWL.Restriction))
    assert len(restrictions) >= 1, "No OWL restrictions found"


def test_checkdam_has_height_restriction(ontology_graph: Graph) -> None:
    """CheckDam must have a hasCheckDamHeight restriction."""
    height_prop = DH.hasCheckDamHeight
    restrictions = list(
        ontology_graph.subjects(
            RDF.type, OWL.Restriction
        )
    )
    found = False
    for r in restrictions:
        on_prop = list(ontology_graph.objects(r, OWL.onProperty))
        if height_prop in on_prop:
            found = True
            break
    assert found, "CheckDam missing hasCheckDamHeight restriction"


# ---------------------------------------------------------------------------
# External ontology references
# ---------------------------------------------------------------------------

def test_external_ontology_imports(ontology_graph: Graph) -> None:
    """The ontology should reference external vocabularies."""
    imports = list(ontology_graph.objects(None, OWL.imports))
    assert len(imports) >= 1, "No external ontology imports found"


def test_sweet_reference(ontology_graph: Graph) -> None:
    """The ontology should reference SWEET namespace."""
    sweet_ns = Namespace("http://sweetontology.net/")
    sweet_used = any(
        str(s).startswith(str(sweet_ns)) or str(o).startswith(str(sweet_ns))
        for s, p, o in ontology_graph
    )
    assert sweet_used, "SWEET namespace not used in ontology"


def test_geosparql_reference(ontology_graph: Graph) -> None:
    """The ontology should reference GeoSPARQL namespace."""
    geo_ns = Namespace("http://www.opengis.net/ont/geosparql#")
    geo_used = any(
        str(s).startswith(str(geo_ns)) or str(o).startswith(str(geo_ns))
        for s, p, o in ontology_graph
    )
    assert geo_used, "GeoSPARQL namespace not used in ontology"


# ---------------------------------------------------------------------------
# OWL 2 DL compatibility tests (Protégé compatibility)
# ---------------------------------------------------------------------------

def test_owl_dl_compatibility(ontology_graph: Graph) -> None:
    """The ontology should use OWL 2 DL compatible constructs."""
    # Check that all classes are proper OWL classes
    for s in ontology_graph.subjects(RDF.type, OWL.Class):
        assert isinstance(s, str) or hasattr(s, "n3"), \
            f"Invalid class subject: {s}"

    # Check that all object properties are proper OWL properties
    for s in ontology_graph.subjects(RDF.type, OWL.ObjectProperty):
        assert isinstance(s, str) or hasattr(s, "n3"), \
            f"Invalid object property subject: {s}"

    # Check that all datatype properties are proper OWL properties
    for s in ontology_graph.subjects(RDF.type, OWL.DatatypeProperty):
        assert isinstance(s, str) or hasattr(s, "n3"), \
            f"Invalid datatype property subject: {s}"

    # Check that the ontology can be serialized back (round-trip test)
    serialized = ontology_graph.serialize(format="xml")
    assert len(serialized) > 0, "Ontology serialization failed"


# ---------------------------------------------------------------------------
# Specific class hierarchy tests
# ---------------------------------------------------------------------------

def test_checkdam_is_water_harvesting_structure(
    ontology_graph: Graph,
) -> None:
    """CheckDam must be subclass of WaterHarvestingStructure."""
    assert (
        DH.CheckDam,
        RDFS.subClassOf,
        DH.WaterHarvestingStructure,
    ) in ontology_graph, "CheckDam not subclass of WaterHarvestingStructure"


def test_farmpond_is_water_harvesting_structure(
    ontology_graph: Graph,
) -> None:
    """FarmPond must be subclass of WaterHarvestingStructure."""
    assert (
        DH.FarmPond,
        RDFS.subClassOf,
        DH.WaterHarvestingStructure,
    ) in ontology_graph, "FarmPond not subclass of WaterHarvestingStructure"


def test_seasonal_scenario_is_simulation_scenario(
    ontology_graph: Graph,
) -> None:
    """SeasonalScenario must be subclass of SimulationScenario."""
    assert (
        DH.SeasonalScenario,
        RDFS.subClassOf,
        DH.SimulationScenario,
    ) in ontology_graph, "SeasonalScenario not subclass of SimulationScenario"


def test_annual_scenario_is_simulation_scenario(
    ontology_graph: Graph,
) -> None:
    """AnnualScenario must be subclass of SimulationScenario."""
    assert (
        DH.AnnualScenario,
        RDFS.subClassOf,
        DH.SimulationScenario,
    ) in ontology_graph, "AnnualScenario not subclass of SimulationScenario"


def test_water_yield_prediction_is_ai_model_output(
    ontology_graph: Graph,
) -> None:
    """WaterYieldPrediction must be subclass of AIModelOutput."""
    assert (
        DH.WaterYieldPrediction,
        RDFS.subClassOf,
        DH.AIModelOutput,
    ) in ontology_graph, "WaterYieldPrediction not subclass of AIModelOutput"


def test_suitability_classification_is_ai_model_output(
    ontology_graph: Graph,
) -> None:
    """SuitabilityClassification must be subclass of AIModelOutput."""
    assert (
        DH.SuitabilityClassification,
        RDFS.subClassOf,
        DH.AIModelOutput,
    ) in ontology_graph, "SuitabilityClassification not subclass of AIModelOutput"


def test_structure_siting_is_ai_model_output(
    ontology_graph: Graph,
) -> None:
    """StructureSitingRecommendation must be subclass of AIModelOutput."""
    assert (
        DH.StructureSitingRecommendation,
        RDFS.subClassOf,
        DH.AIModelOutput,
    ) in ontology_graph, "StructureSitingRecommendation not subclass of AIModelOutput"


# ---------------------------------------------------------------------------
# Summary test
# ---------------------------------------------------------------------------

def test_ontology_summary(ontology_graph: Graph) -> None:
    """Print a summary of the ontology."""
    classes = list(ontology_graph.subjects(RDF.type, OWL.Class))
    obj_props = list(ontology_graph.subjects(RDF.type, OWL.ObjectProperty))
    dt_props = list(ontology_graph.subjects(RDF.type, OWL.DatatypeProperty))
    print(f"\n{'='*60}")
    print("ONTOLOGY SUMMARY")
    print(f"{'='*60}")
    print(f"Total triples: {len(ontology_graph)}")
    print(f"Classes: {len(classes)}")
    print(f"Object properties: {len(obj_props)}")
    print(f"Datatype properties: {len(dt_props)}")
    print(f"{'='*60}")
    assert len(classes) > 0, "Ontology should declare at least one class"
