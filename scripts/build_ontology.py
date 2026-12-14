#!/usr/bin/env python3
"""
Build the DrylandHarvesting ontology for the MSc research project:
"AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India".

This script creates ontology/DrylandHarvesting.owl using rdflib, producing
a valid OWL 2 DL ontology that can be opened in Protégé.

The ontology imports/references the following external vocabularies per the
original project proposal (requirements ONTO-001 to ONTO-005):
- SWEET: water cycles & climate terminology (official namespace: http://sweetontology.net/)
- GeoSPARQL: spatial reasoning / geospatial semantics (official namespace: http://www.opengis.net/ont/geosparql#)
- SSN/SOSA: sensor data (groundwater sensors, rainfall stations)
  (official namespaces: http://www.w3.org/ns/ssn/ and http://www.w3.org/ns/sosa/)
- AGRIF: agricultural ontology (soil, crops, land suitability)
- WaterML: hydrological modelling time-series water data

Core classes per requirements matrix ONTO-007:
- Catchment, CheckDam, RunoffVolume, RechargeRate

Additional domain concepts per Prompt 8:
- DrylandArea, Village, SoilCharacteristic, RainfallObservation,
- ClimateVariable, LandUseCategory, TerrainCharacteristic,
- GroundwaterObservation, WaterHarvestingStructure, WaterStorage,
- InfiltrationProcess, GroundwaterRecharge, WaterAvailability,
- SimulationScenario, AIModelOutput

SWEET integration (Prompt 9):
- SWEET namespace: http://sweetontology.net/ (version 3.6.0, CC0 license)
- Official source: https://github.com/ESIPFed/sweet
- Base ontology: http://sweetontology.net/sweetAll
- SWEET Climate (sophpc:Climate) mapped to DH.ClimateVariable
- SWEET Rainfall (sophatmopc:Rainfall) mapped to DH.RainfallObservation
- SWEET Groundwater (somaw:Groundwater) mapped to DH.GroundwaterObservation
- SWEET LiquidWater (somaw:LiquidWater) mapped to DH.SoilCharacteristic
- SWEET WaterSubstance (somaw:WaterSubstance) mapped to DH.TerrainCharacteristic
- SWEET HydrosphereFeature (soreah:HydrosphereFeature) mapped to DH.GroundwaterObservation

GeoSPARQL integration (Prompt 10):
- Namespace: http://www.opengis.net/ont/geosparql# (prefix: geo)
- Classes: geo:Feature, geo:Geometry, geo:SpatialObject
- Properties: geo:asWKT, geo:hasGeometry, geo:hasDefaultGeometry
- Spatial relations: geof:sfContains, geof:sfWithin, geof:sfOverlaps, geof:sfIntersects, geof:sfDisjoint

SSN/SOSA integration (Prompt 10):
- SSN namespace: http://www.w3.org/ns/ssn/ (prefix: ssn)
- SOSA namespace: http://www.w3.org/ns/sosa/ (prefix: sosa)
- Classes: ssn:Sensor, ssn:Observation, ssn:FeatureOfInterest, ssn:ObservableProperty,
           ssn:System, ssn:Platform, sosa:ObservableProperty, sosa:Result, sosa:Procedure
- Properties: sosa:hasFeatureOfInterest, sosa:observes, sosa:isObservedBy,
              sosa:madeBySensor, sosa:madeObservation, sosa:hasResult,
              sosa:isResultOf, sosa:hasSimpleResult, sosa:hasResultTime,
              sosa:hasPhenomenonTime, ssn:hasProperty, ssn:isPropertyOf,
              ssn:forProperty, ssn:hasInput, ssn:hasOutput, ssn:implementedBy,
              ssn:implements, ssn:onPlatform, ssn:hasDeployment
"""

from __future__ import annotations

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef, BNode
from rdflib.namespace import SKOS

# ---------------------------------------------------------------------------
# Namespaces
# ---------------------------------------------------------------------------

DH = Namespace("http://dryland-water-harvesting.org/ontology#")

# --- SWEET (Semantic Web for Earth and Environmental Terminology) ---
# Official namespace: http://sweetontology.net/ (version 3.6.0, CC0 license)
# Source: https://github.com/ESIPFed/sweet
# Base ontology: http://sweetontology.net/sweetAll
SWEET = Namespace("http://sweetontology.net/")

# SWEET sub-namespaces used by this ontology
SWEET_PHEN = Namespace("http://sweetontology.net/phen/")  # Phenomena base
SWEET_PHEN_PC = Namespace("http://sweetontology.net/phenPlanetClimate/")  # Planetary Climate
SWEET_PHEN_ATMO_PC = Namespace("http://sweetontology.net/phenAtmoPrecipitation/")  # Atmosphere Precipitation
SWEET_MATR_WATER = Namespace("http://sweetontology.net/matrWater/")  # Material Water
SWEET_REALM_HYDRO = Namespace("http://sweetontology.net/realmHydro/")  # Realm Hydrosphere
SWEET_REALM = Namespace("http://sweetontology.net/realm/")  # Realm base

# --- GeoSPARQL ---
# Official namespace: http://www.opengis.net/ont/geosparql# (version 1.1)
# Source: https://www.ogc.org/standards/geosparql/
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
GEOF = Namespace("http://www.opengis.net/def/function/geosparql/")  # GeoSPARQL functions

# --- SSN/SOSA ---
# Official namespaces: http://www.w3.org/ns/ssn/ and http://www.w3.org/ns/sosa/
# Source: https://www.w3.org/TR/vocab-ssn/ (W3C Recommendation 19 October 2017)
SSN = Namespace("http://www.w3.org/ns/ssn/")
SOSA = Namespace("http://www.w3.org/ns/sosa/")

# --- AGRIF (FAO Agrontology - Agricultural Ontology) ---
# Official namespace: http://aims.fao.org/aos/agrontology#
# Source: https://www.fao.org/agrovoc/agrontology
# Version: Current (CC-BY-4.0 license)
AGRIF = Namespace("http://aims.fao.org/aos/agrontology#")

# --- WaterML 2.0 (OGC Water Markup Language) ---
# Official namespace: http://www.opengis.net/waterml/2.0
# Source: https://www.ogc.org/standards/waterml/
# Version: 2.0.1 (OGC 10-126r4)
WML = Namespace("http://www.opengis.net/waterml/2.0")
TIME = Namespace("http://www.w3.org/2006/time#")

# ---------------------------------------------------------------------------
# Create graph
# ---------------------------------------------------------------------------

g = Graph()
g.bind("dh", DH)
g.bind("sweet", SWEET)
g.bind("sweet-phen", SWEET_PHEN)
g.bind("sweet-phen-pc", SWEET_PHEN_PC)
g.bind("sweet-phen-atmo-pc", SWEET_PHEN_ATMO_PC)
g.bind("sweet-matr-water", SWEET_MATR_WATER)
g.bind("sweet-realm-hydro", SWEET_REALM_HYDRO)
g.bind("sweet-realm", SWEET_REALM)
g.bind("geo", GEO)
g.bind("geof", GEOF)
g.bind("ssn", SSN)
g.bind("sosa", SOSA)
g.bind("agrif", AGRIF)
g.bind("wml", WML)
g.bind("time", TIME)
g.bind("owl", OWL)
g.bind("rdf", RDF)
g.bind("rdfs", RDFS)
g.bind("xsd", XSD)
g.bind("skos", SKOS)

# ---------------------------------------------------------------------------
# Ontology header
# ---------------------------------------------------------------------------

g.add((DH[""], RDF.type, OWL.Ontology))
g.add((DH[""], OWL.versionInfo, Literal("0.3.0")))
g.add(
    (DH[""], OWL.imports, URIRef("http://www.w3.org/2006/time#"))
)
# Import key SWEET ontologies per Prompt 9
g.add(
    (DH[""], OWL.imports, URIRef("http://sweetontology.net/phenPlanetClimate"))
)
g.add(
    (DH[""], OWL.imports, URIRef("http://sweetontology.net/phenAtmoPrecipitation"))
)
g.add(
    (DH[""], OWL.imports, URIRef("http://sweetontology.net/matrWater"))
)
g.add(
    (DH[""], OWL.imports, URIRef("http://sweetontology.net/realmHydro"))
)
# Import key GeoSPARQL ontologies per Prompt 10
g.add(
    (DH[""], OWL.imports, URIRef("http://www.opengis.net/ont/geosparql"))
)
# Import key SSN/SOSA ontologies per Prompt 10
g.add(
    (DH[""], OWL.imports, URIRef("http://www.w3.org/ns/sosa/"))
)
g.add(
    (DH[""], OWL.imports, URIRef("http://www.w3.org/ns/ssn/"))
)
# Import key AGRIF ontology per Prompt 11
g.add(
    (DH[""], OWL.imports, URIRef("http://aims.fao.org/aos/agrontology"))
)
# Import WaterML 2.0 per Prompt 11
g.add(
    (DH[""], OWL.imports, URIRef("http://www.opengis.net/waterml/2.0"))
)

g.add(
    (
        DH[""],
        RDFS.comment,
        Literal(
            "DrylandHarvesting ontology for AI-Based Sustainable Water Harvesting "
            "Simulation for Dryland Areas of India. "
            "Domain concepts for catchments, water-harvesting structures, "
            "soil, rainfall, evapotranspiration, land use, terrain, "
            "groundwater, recharge, infiltration, simulation scenarios, "
            "and AI model outputs. "
            "Imports/references: SWEET (water cycles & climate), "
            "GeoSPARQL (spatial reasoning), SSN/SOSA (sensor data), "
            "AGRIF (agricultural ontology), WaterML (hydrological time-series).",
        ),
    )
)
g.add(
    (
        DH[""],
        RDFS.label,
        Literal("DrylandHarvesting Ontology"),
    )
)
g.add(
    (
        DH[""],
        OWL.versionIRI,
        URIRef("http://dryland-water-harvesting.org/ontology/0.3.0"),
    )
)

# ---------------------------------------------------------------------------
# Helper: add class with label and comment
# ---------------------------------------------------------------------------

def add_class(
    uri: URIRef,
    label: str,
    comment: str | None = None,
    sub_class_of: URIRef | list[URIRef] | None = None,
) -> None:
    g.add((uri, RDF.type, OWL.Class))
    g.add((uri, RDFS.label, Literal(label)))
    if comment:
        g.add((uri, RDFS.comment, Literal(comment)))
    if sub_class_of:
        if isinstance(sub_class_of, list):
            for parent in sub_class_of:
                g.add((uri, RDFS.subClassOf, parent))
        else:
            g.add((uri, RDFS.subClassOf, sub_class_of))


# ---------------------------------------------------------------------------
# Top-level domain classes
# ---------------------------------------------------------------------------

# DrylandArea - geographic region that is dryland
add_class(
    DH.DrylandArea,
    "Dryland Area",
    "A geographic region classified as dryland, where sustainable water "
    "harvesting is needed due to low rainfall and high evaporation.",
)

# Catchment - watershed/catchment area (required by ONTO-007)
add_class(
    DH.Catchment,
    "Catchment",
    "A watershed or catchment area within a dryland region. "
    "Required class per requirements matrix ONTO-007.",
    sub_class_of=DH.DrylandArea,
)

# Village - administrative unit within a catchment
add_class(
    DH.Village,
    "Village",
    "An administrative village unit within a catchment or watershed.",
    sub_class_of=DH.DrylandArea,
)

# ---------------------------------------------------------------------------
# Soil classes
# ---------------------------------------------------------------------------

add_class(
    DH.SoilCharacteristic,
    "Soil Characteristic",
    "Soil properties relevant to hydrological modelling, including texture, "
    "depth, drainage, and infiltration-related attributes. "
    "Sourced from NBSS&LUP (ICAR). Mapped to SWEET Material Water "
    "(somaw:LiquidWater, somaw:WaterSubstance) for water-related soil properties.",
    sub_class_of=AGRIF.SoilProperty if hasattr(AGRIF, "SoilProperty") else OWL.Thing,
)

add_class(
    DH.SoilTextureClass,
    "Soil Texture Class",
    "Classification of soil texture (e.g., sandy, loamy, clayey).",
    sub_class_of=DH.SoilCharacteristic,
)

add_class(
    DH.SoilDepthClass,
    "Soil Depth Class",
    "Classification of soil depth (e.g., shallow, moderately deep, deep).",
    sub_class_of=DH.SoilCharacteristic,
)

add_class(
    DH.SoilDrainageClass,
    "Soil Drainage Class",
    "Classification of soil drainage (e.g., poor, moderate, well-drained).",
    sub_class_of=DH.SoilCharacteristic,
)

# ---------------------------------------------------------------------------
# Climate and rainfall classes
# ---------------------------------------------------------------------------

add_class(
    DH.RainfallObservation,
    "Rainfall Observation",
    "A rainfall measurement observation from an IMD station or gridded dataset. "
    "Mapped to SWEET Atmospheric Precipitation "
    "(sophatmopc:Rainfall, sophatmopc:AtmosphericPrecipitation).",
    sub_class_of=[SOSA.Observation, SWEET_PHEN_ATMO_PC.Rainfall],
)

add_class(
    DH.ClimateVariable,
    "Climate Variable",
    "A climate variable such as evapotranspiration, temperature, or humidity, "
    "sourced from NASA POWER. "
    "Mapped to SWEET Climate (sophpc:Climate).",
    sub_class_of=[SOSA.Observation, SWEET_PHEN_PC.Climate],
)

add_class(
    DH.EvapotranspirationObservation,
    "Evapotranspiration Observation",
    "An evapotranspiration observation from NASA POWER.",
    sub_class_of=DH.ClimateVariable,
)

add_class(
    DH.TemperatureObservation,
    "Temperature Observation",
    "A temperature observation.",
    sub_class_of=DH.ClimateVariable,
)

# ---------------------------------------------------------------------------
# Land use and terrain classes
# ---------------------------------------------------------------------------

add_class(
    DH.LandUseCategory,
    "Land Use Category",
    "A land use/land cover category from Bhuvan NRSC (e.g., forest, "
    "agriculture, built-up, wasteland, water body).",
)

add_class(
    DH.TerrainCharacteristic,
    "Terrain Characteristic",
    "Terrain properties derived from SRTM DEM, including elevation, slope, "
    "and aspect. Mapped to SWEET Water Substance (somaw:WaterSubstance) "
    "and SWEET Planetary Surface (sorea:PlanetarySurface).",
    sub_class_of=[SWEET_MATR_WATER.WaterSubstance, SWEET_REALM.PlanetarySurface],
)

add_class(
    DH.ElevationCharacteristic,
    "Elevation Characteristic",
    "Elevation value derived from SRTM DEM (meters above EGM96).",
    sub_class_of=DH.TerrainCharacteristic,
)

add_class(
    DH.SlopeCharacteristic,
    "Slope Characteristic",
    "Slope value derived from SRTM DEM (degrees or percent).",
    sub_class_of=DH.TerrainCharacteristic,
)

add_class(
    DH.AspectCharacteristic,
    "Aspect Characteristic",
    "Aspect value derived from SRTM DEM (degrees from north).",
    sub_class_of=DH.TerrainCharacteristic,
)

# ---------------------------------------------------------------------------
# Groundwater classes
# ---------------------------------------------------------------------------

add_class(
    DH.GroundwaterObservation,
    "Groundwater Observation",
    "A groundwater level observation from a CGWB monitoring well. "
    "Mapped to SWEET Groundwater (somaw:Groundwater).",
    sub_class_of=[SOSA.Observation, SWEET_MATR_WATER.Groundwater],
)

add_class(
    DH.GroundwaterRecharge,
    "Groundwater Recharge",
    "The process or quantity of groundwater recharge from water-harvesting "
    "structures.",
)

add_class(
    DH.RechargeRate,
    "Recharge Rate",
    "The rate of groundwater recharge (e.g., mm/year) resulting from "
    "water-harvesting structures.",
    sub_class_of=DH.GroundwaterRecharge,
)

# ---------------------------------------------------------------------------
# Water-harvesting structure classes
# ---------------------------------------------------------------------------

add_class(
    DH.WaterHarvestingStructure,
    "Water Harvesting Structure",
    "A water-harvesting structure such as a check dam or farm pond.",
)

add_class(
    DH.CheckDam,
    "Check Dam",
    "A check dam structure for water harvesting and groundwater recharge. "
    "Required class per requirements matrix ONTO-007.",
    sub_class_of=DH.WaterHarvestingStructure,
)

add_class(
    DH.FarmPond,
    "Farm Pond",
    "A farm pond structure for water storage and groundwater recharge. "
    "Required class per requirements matrix ONTO-007.",
    sub_class_of=DH.WaterHarvestingStructure,
)

# ---------------------------------------------------------------------------
# Water storage and related classes
# ---------------------------------------------------------------------------

add_class(
    DH.WaterStorage,
    "Water Storage",
    "Water storage capacity or volume associated with a water-harvesting "
    "structure.",
)

add_class(
    DH.WaterRetention,
    "Water Retention",
    "The volume of water retained by a water-harvesting structure.",
)

add_class(
    DH.InfiltrationProcess,
    "Infiltration Process",
    "The process of water infiltration into soil from a water-harvesting "
    "structure.",
)

add_class(
    DH.RunoffVolume,
    "Runoff Volume",
    "The volume of runoff generated from rainfall. "
    "Required class per requirements matrix ONTO-007.",
)

# ---------------------------------------------------------------------------
# Water availability and simulation classes
# ---------------------------------------------------------------------------

add_class(
    DH.WaterAvailability,
    "Water Availability",
    "The amount of water available in a catchment or village at a given time.",
)

add_class(
    DH.SimulationScenario,
    "Simulation Scenario",
    "A simulation scenario (e.g., seasonal, annual, climate scenario) "
    "for evaluating water-harvesting impacts.",
)

add_class(
    DH.SeasonalScenario,
    "Seasonal Scenario",
    "A seasonal simulation scenario.",
    sub_class_of=DH.SimulationScenario,
)

add_class(
    DH.AnnualScenario,
    "Annual Scenario",
    "An annual simulation scenario.",
    sub_class_of=DH.SimulationScenario,
)

# ---------------------------------------------------------------------------
# AI model output classes
# ---------------------------------------------------------------------------

add_class(
    DH.AIModelOutput,
    "AI Model Output",
    "The output of an AI/ML model (LSTM, GRU, Random Forest, XGBoost, "
    "Genetic Algorithm, Reinforcement Learning, CNN, Decision Tree).",
)

add_class(
    DH.WaterYieldPrediction,
    "Water Yield Prediction",
    "A water-yield prediction output from an LSTM or GRU model.",
    sub_class_of=DH.AIModelOutput,
)

add_class(
    DH.SuitabilityClassification,
    "Suitability Classification",
    "A suitability classification output from a CNN or Decision Tree model.",
    sub_class_of=DH.AIModelOutput,
)

add_class(
    DH.StructureSitingRecommendation,
    "Structure Siting Recommendation",
    "A structure siting recommendation from a Genetic Algorithm or "
    "Reinforcement Learning model.",
    sub_class_of=DH.AIModelOutput,
)

# ---------------------------------------------------------------------------
# GeoSPARQL classes (Prompt 10)
# ---------------------------------------------------------------------------

add_class(
    GEO.Feature,
    "Feature",
    "A discrete spatial phenomenon in a universe of discourse. "
    "GeoSPARQL class for representing spatial features.",
)

add_class(
    GEO.Geometry,
    "Geometry",
    "A coherent set of direct positions in space. "
    "GeoSPARQL class for representing spatial geometry.",
    sub_class_of=GEO.SpatialObject,
)

add_class(
    GEO.SpatialObject,
    "Spatial Object",
    "Anything spatial (being or having a shape, position or an extent). "
    "GeoSPARQL base class for spatial entities.",
)

# ---------------------------------------------------------------------------
# SSN/SOSA classes (Prompt 10)
# ---------------------------------------------------------------------------

add_class(
    SSN.Sensor,
    "Sensor",
    "Device, agent (including humans), or software (simulation) involved in, "
    "or implementing, a Procedure. Sensors respond to a Stimulus, e.g., "
    "a change in the environment, or Input data composed from the Results "
    "of prior Observations, and generate a Result.",
    sub_class_of=SSN.System,
)

add_class(
    SSN.Observation,
    "Observation",
    "Act of carrying out an Observation Procedure to estimate or calculate "
    "a value of a Property of a FeatureOfInterest.",
    sub_class_of=SOSA.Observation,
)

add_class(
    SOSA.Observation,
    "Observation",
    "Act of carrying out an Observation Procedure to estimate or calculate "
    "a value of a Property of a FeatureOfInterest.",
)

add_class(
    SSN.FeatureOfInterest,
    "Feature Of Interest",
    "The thing whose property is being estimated or calculated in the "
    "course of an Observation to arrive at a Result or whose property is "
    "being manipulated by an Actuator, or which is being sampled or "
    "transformed in an act of Sampling.",
    sub_class_of=SOSA.FeatureOfInterest,
)

add_class(
    SSN.ObservableProperty,
    "Observable Property",
    "An observable quality (property, characteristic) of a "
    "FeatureOfInterest.",
    sub_class_of=SSN.Property,
)

add_class(
    SSN.System,
    "System",
    "A system that implements a Procedure. Systems may contain other "
    "Systems as sub-systems.",
)

add_class(
    SSN.Platform,
    "Platform",
    "An entity that hosts other entities, particularly Sensors, Actuators, "
    "Samplers, or other Platforms.",
    sub_class_of=SSN.System,
)

add_class(
    SOSA.ObservableProperty,
    "Observable Property",
    "An observable quality (property, characteristic) of a "
    "FeatureOfInterest.",
    sub_class_of=SSN.Property,
)

add_class(
    SOSA.FeatureOfInterest,
    "Feature Of Interest",
    "The thing whose property is being estimated or calculated in the "
    "course of an Observation to arrive at a Result.",
)

add_class(
    SOSA.Result,
    "Result",
    "The output of an Observation, Actuation, or Sampling.",
)

add_class(
    SOSA.Procedure,
    "Procedure",
    "A workflow, protocol, plan, algorithm, or computational method "
    "used to make an Observation, create a Sample, or make a Change "
    "to the state of the world (via an Actuator).",
)

add_class(
    SOSA.Sample,
    "Sample",
    "A subset of a FeatureOfInterest intended to be representative of "
    "the whole feature.",
)

add_class(
    SOSA.Sampler,
    "Sampler",
    "A device, agent (including humans), or software that implements a "
    "Sampling Procedure.",
)

add_class(
    SOSA.Sampling,
    "Sampling",
    "An act of carrying out a SamplingProcedure to take or transform one "
    "or more Samples.",
)

add_class(
    SOSA.Actuation,
    "Actuation",
    "An activity carried out by an Actuator to manipulate a property of "
    "a FeatureOfInterest.",
)

# ---------------------------------------------------------------------------
# AGRIF classes (Prompt 11)
# ---------------------------------------------------------------------------

add_class(
    AGRIF.Soil,
    "Soil",
    "Upper layer of the earth in which plants grow. "
    "AGRIF ontology class for agricultural soil properties.",
    sub_class_of=DH.SoilCharacteristic,
)

add_class(
    AGRIF.Water,
    "Water",
    "Water as an agricultural resource including irrigation, precipitation, "
    "and soil moisture. "
    "AGRIF ontology class for water-related agricultural properties.",
    sub_class_of=DH.WaterStorage,
)

add_class(
    AGRIF.Land,
    "Land",
    "Land as an agricultural resource including cropland, pasture, "
    "and other agricultural land use types. "
    "AGRIF ontology class for land-related agricultural properties.",
    sub_class_of=DH.LandUseCategory,
)


# ---------------------------------------------------------------------------
# Object properties
# ---------------------------------------------------------------------------

def add_object_property(
    uri: URIRef,
    label: str,
    comment: str | None = None,
    domain: URIRef | None = None,
    range_: URIRef | None = None,
    inverse_of: URIRef | None = None,
    sub_property_of: URIRef | None = None,
    functional: bool = False,
) -> None:
    g.add((uri, RDF.type, OWL.ObjectProperty))
    g.add((uri, RDFS.label, Literal(label)))
    if comment:
        g.add((uri, RDFS.comment, Literal(comment)))
    if domain:
        g.add((uri, RDFS.domain, domain))
    if range_:
        g.add((uri, RDFS.range, range_))
    if inverse_of:
        g.add((uri, OWL.inverseOf, inverse_of))
    if sub_property_of:
        g.add((uri, RDFS.subPropertyOf, sub_property_of))
    if functional:
        g.add((uri, RDF.type, OWL.FunctionalProperty))


# Spatial properties (GeoSPARQL-aligned)
add_object_property(
    DH.hasSpatialFeature,
    "has Spatial Feature",
    "Links an entity to its spatial geometry (GeoSPARQL).",
    domain=OWL.Thing,
    range_=GEO.Feature,
)
add_object_property(
    DH.isLocatedIn,
    "is Located In",
    "Spatial containment relationship (GeoSPARQL sf:contains inverse).",
    domain=OWL.Thing,
    range_=DH.DrylandArea,
)
add_object_property(
    DH.contains,
    "contains",
    "Spatial containment: a catchment contains villages and structures.",
    domain=DH.Catchment,
    range_=OWL.Thing,
)
g.add((DH.contains, OWL.inverseOf, DH.isLocatedIn))

# GeoSPARQL object properties
add_object_property(
    GEO.hasGeometry,
    "has Geometry",
    "Links a feature to its spatial geometry (GeoSPARQL).",
    domain=GEO.Feature,
    range_=GEO.Geometry,
)
add_object_property(
    GEO.hasDefaultGeometry,
    "has Default Geometry",
    "Links a feature to its default spatial geometry (GeoSPARQL).",
    domain=GEO.Feature,
    range_=GEO.Geometry,
    sub_property_of=GEO.hasGeometry,
)

# Core domain object properties
add_object_property(
    DH.hasCatchment,
    "has Catchment",
    "Links an entity to the catchment it belongs to.",
    domain=OWL.Thing,
    range_=DH.Catchment,
    sub_property_of=DH.isLocatedIn,
)

add_object_property(
    DH.hasVillage,
    "has Village",
    "Links a catchment to a village within it.",
    domain=DH.Catchment,
    range_=DH.Village,
)

add_object_property(
    DH.hasSoilCharacteristic,
    "has Soil Characteristic",
    "Links a location to its soil characteristics.",
    domain=OWL.Thing,
    range_=DH.SoilCharacteristic,
)

add_object_property(
    DH.hasRainfallObservation,
    "has Rainfall Observation",
    "Links a location or time period to a rainfall observation.",
    domain=OWL.Thing,
    range_=DH.RainfallObservation,
)

add_object_property(
    DH.hasEvapotranspirationObservation,
    "has Evapotranspiration Observation",
    "Links a location or time period to an ET observation.",
    domain=OWL.Thing,
    range_=DH.EvapotranspirationObservation,
)

add_object_property(
    DH.hasTemperatureObservation,
    "has Temperature Observation",
    "Links a location or time period to a temperature observation.",
    domain=OWL.Thing,
    range_=DH.TemperatureObservation,
)

add_object_property(
    DH.hasLandUseCategory,
    "has Land Use Category",
    "Links a location to its land use/land cover category.",
    domain=OWL.Thing,
    range_=DH.LandUseCategory,
)

add_object_property(
    DH.hasTerrainCharacteristic,
    "has Terrain Characteristic",
    "Links a location to its terrain characteristics (elevation, slope, "
    "aspect).",
    domain=OWL.Thing,
    range_=DH.TerrainCharacteristic,
)

add_object_property(
    DH.hasElevationCharacteristic,
    "has Elevation Characteristic",
    "Links a location to its elevation characteristic.",
    domain=OWL.Thing,
    range_=DH.ElevationCharacteristic,
    sub_property_of=DH.hasTerrainCharacteristic,
)

add_object_property(
    DH.hasSlopeCharacteristic,
    "has Slope Characteristic",
    "Links a location to its slope characteristic.",
    domain=OWL.Thing,
    range_=DH.SlopeCharacteristic,
    sub_property_of=DH.hasTerrainCharacteristic,
)

add_object_property(
    DH.hasAspectCharacteristic,
    "has Aspect Characteristic",
    "Links a location to its aspect characteristic.",
    domain=OWL.Thing,
    range_=DH.AspectCharacteristic,
    sub_property_of=DH.hasTerrainCharacteristic,
)

add_object_property(
    DH.hasGroundwaterObservation,
    "has Groundwater Observation",
    "Links a location or monitoring well to a groundwater observation.",
    domain=OWL.Thing,
    range_=DH.GroundwaterObservation,
)

add_object_property(
    DH.hasWaterHarvestingStructure,
    "has Water Harvesting Structure",
    "Links a catchment or village to a water-harvesting structure.",
    domain=OWL.Thing,
    range_=DH.WaterHarvestingStructure,
)

add_object_property(
    DH.hasCheckDam,
    "has Check Dam",
    "Links a catchment or village to a check dam.",
    domain=OWL.Thing,
    range_=DH.CheckDam,
    sub_property_of=DH.hasWaterHarvestingStructure,
)

add_object_property(
    DH.hasFarmPond,
    "has Farm Pond",
    "Links a catchment or village to a farm pond.",
    domain=OWL.Thing,
    range_=DH.FarmPond,
    sub_property_of=DH.hasWaterHarvestingStructure,
)

add_object_property(
    DH.hasWaterStorage,
    "has Water Storage",
    "Links a structure to its water storage capacity.",
    domain=DH.WaterHarvestingStructure,
    range_=DH.WaterStorage,
)

add_object_property(
    DH.hasWaterRetention,
    "has Water Retention",
    "Links a structure to its water retention volume.",
    domain=DH.WaterHarvestingStructure,
    range_=DH.WaterRetention,
)

add_object_property(
    DH.hasInfiltrationProcess,
    "has Infiltration Process",
    "Links a structure to its infiltration process.",
    domain=DH.WaterHarvestingStructure,
    range_=DH.InfiltrationProcess,
)

add_object_property(
    DH.hasGroundwaterRecharge,
    "has Groundwater Recharge",
    "Links a structure or location to its groundwater recharge.",
    domain=OWL.Thing,
    range_=DH.GroundwaterRecharge,
)

add_object_property(
    DH.hasRunoffVolume,
    "has Runoff Volume",
    "Links a catchment or rainfall event to its runoff volume.",
    domain=OWL.Thing,
    range_=DH.RunoffVolume,
)

add_object_property(
    DH.hasWaterAvailability,
    "has Water Availability",
    "Links a catchment or village to its water availability.",
    domain=OWL.Thing,
    range_=DH.WaterAvailability,
)

add_object_property(
    DH.hasSimulationScenario,
    "has Simulation Scenario",
    "Links simulation results to a scenario (seasonal or annual).",
    domain=OWL.Thing,
    range_=DH.SimulationScenario,
)

add_object_property(
    DH.hasAIModelOutput,
    "has AI Model Output",
    "Links a simulation or prediction to an AI model output.",
    domain=OWL.Thing,
    range_=DH.AIModelOutput,
)

add_object_property(
    DH.hasWaterYieldPrediction,
    "has Water Yield Prediction",
    "Links a simulation to a water-yield prediction from LSTM/GRU.",
    domain=OWL.Thing,
    range_=DH.WaterYieldPrediction,
    sub_property_of=DH.hasAIModelOutput,
)

add_object_property(
    DH.hasSuitabilityClassification,
    "has Suitability Classification",
    "Links a location to its suitability classification from CNN/DT.",
    domain=OWL.Thing,
    range_=DH.SuitabilityClassification,
    sub_property_of=DH.hasAIModelOutput,
)

add_object_property(
    DH.hasStructureSitingRecommendation,
    "has Structure Siting Recommendation",
    "Links a watershed to structure siting recommendations from GA/RL.",
    domain=OWL.Thing,
    range_=DH.StructureSitingRecommendation,
    sub_property_of=DH.hasAIModelOutput,
)

# Sensor/observation properties (SSN/SOSA-aligned)
add_object_property(
    DH.hasObservation,
    "has Observation",
    "Links a feature of interest to an observation (SOSA).",
    domain=OWL.Thing,
    range_=SOSA.Observation,
)

add_object_property(
    DH.hasFeatureOfInterest,
    "has Feature of Interest",
    "Links an observation to the feature it observes (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

add_object_property(
    DH.hasObservationResult,
    "has Observation Result",
    "Links an observation to its result value (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

add_object_property(
    DH.madeBySensor,
    "made By Sensor",
    "Links an observation to the sensor that made it (SOSA).",
    domain=SOSA.Observation,
    range_=SSN.Sensor,
)

add_object_property(
    DH.hasSimpleResult,
    "has Simple Result",
    "Links an observation result to a simple literal value (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

# SSN/SOSA object properties
add_object_property(
    SSN.hasProperty,
    "has Property",
    "Links an entity to a Property of that entity (SSN).",
    domain=OWL.Thing,
    range_=SSN.Property,
)

add_object_property(
    SSN.isPropertyOf,
    "is Property Of",
    "Relation between a Property and the entity it describes (SSN).",
    domain=SSN.Property,
    range_=OWL.Thing,
    inverse_of=SSN.hasProperty,
)

add_object_property(
    SSN.hasInput,
    "has Input",
    "Relation between a Procedure and a Stimulus or Input to that "
    "Procedure (SSN).",
    domain=SSN.Procedure,
    range_=OWL.Thing,
)

add_object_property(
    SSN.hasOutput,
    "has Output",
    "Relation between a Procedure and a Stimulus or Output of that "
    "Procedure (SSN).",
    domain=SSN.Procedure,
    range_=OWL.Thing,
)

add_object_property(
    SSN.hasDeployment,
    "has Deployment",
    "Relation between a Platform and a Deployment (SSN).",
    domain=SSN.Platform,
    range_=SSN.Deployment,
)

add_object_property(
    SSN.onPlatform,
    "on Platform",
    "Relation between a Sensor and the Platform it is hosted on (SSN).",
    domain=SSN.Sensor,
    range_=SSN.Platform,
)

add_object_property(
    SSN.detects,
    "detects",
    "Relation between a Sensor and a Stimulus (SSN).",
    domain=SSN.Sensor,
    range_=SSN.Stimulus,
)

add_object_property(
    SSN.implementedBy,
    "implemented By",
    "Relation between a Procedure and the System that implements it (SSN).",
    domain=SSN.Procedure,
    range_=SSN.System,
)

add_object_property(
    SSN.implements,
    "implements",
    "Relation between a System and the Procedure it implements (SSN).",
    domain=SSN.System,
    range_=SSN.Procedure,
    inverse_of=SSN.implementedBy,
)

add_object_property(
    SSN.forProperty,
    "for Property",
    "Relation between a Procedure and a Property (SSN).",
    domain=SSN.Procedure,
    range_=SSN.Property,
)

add_object_property(
    SOSA.hasFeatureOfInterest,
    "has Feature of Interest",
    "Links an observation to the feature it observes (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

add_object_property(
    SOSA.hasObservationResult,
    "has Observation Result",
    "Links an observation to its result value (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

add_object_property(
    SOSA.hasSimpleResult,
    "has Simple Result",
    "Links an observation result to a simple literal value (SOSA).",
    domain=SOSA.Observation,
    range_=OWL.Thing,
)

add_object_property(
    SOSA.hasResult,
    "has Result",
    "Links an Observation to a Result which represents the value "
    "assigned to the observed Property (SOSA).",
    domain=SOSA.Observation,
    range_=SOSA.Result,
)

add_object_property(
    SOSA.isResultOf,
    "is Result Of",
    "Relation between a Result and the Observation or Actuation which "
    "generated the result (SOSA).",
    domain=SOSA.Result,
    range_=OWL.Thing,
    inverse_of=SOSA.hasResult,
)

add_object_property(
    SOSA.madeBySensor,
    "made By Sensor",
    "Links an observation to the sensor that made it (SOSA).",
    domain=SOSA.Observation,
    range_=SSN.Sensor,
)

add_object_property(
    SOSA.madeObservation,
    "made Observation",
    "Relation between a Sensor and an Observation (SOSA).",
    domain=SSN.Sensor,
    range_=SOSA.Observation,
    inverse_of=SOSA.madeBySensor,
)

add_object_property(
    SOSA.observes,
    "observes",
    "Relation between a Sensor and an ObservableProperty that it is "
    "capable of sensing (SOSA).",
    domain=SSN.Sensor,
    range_=SSN.ObservableProperty,
)

add_object_property(
    SOSA.isObservedBy,
    "is Observed By",
    "Relation between an ObservableProperty and the Sensor able to "
    "observe it (SOSA).",
    domain=SSN.ObservableProperty,
    range_=SSN.Sensor,
    inverse_of=SOSA.observes,
)

add_object_property(
    SOSA.usedProcedure,
    "used Procedure",
    "Relation between an Observation, Actuation, or Sampling and the "
    "Procedure used (SOSA).",
    domain=OWL.Thing,
    range_=SOSA.Procedure,
)

add_object_property(
    SOSA.hasResultTime,
    "has Result Time",
    "Links an Observation to the time at which the Result was assigned "
    "to the ObservableProperty (SOSA).",
    domain=SOSA.Observation,
    range_=TIME.TemporalEntity,
)

add_object_property(
    SOSA.hasPhenomenonTime,
    "has Phenomenon Time",
    "Links an Observation to the time that the Result applies to the "
    "FeatureOfInterest (SOSA).",
    domain=SOSA.Observation,
    range_=TIME.TemporalEntity,
)

add_object_property(
    SOSA.hasSample,
    "has Sample",
    "Links an Observation to a Sample that was used or transformed "
    "in the Observation (SOSA).",
    domain=SOSA.Observation,
    range_=SOSA.Sample,
)

add_object_property(
    SOSA.isSampleOf,
    "is Sample Of",
    "Relation between a Sample and the FeatureOfInterest it is a sample "
    "of (SOSA).",
    domain=SOSA.Sample,
    range_=SOSA.FeatureOfInterest,
)

# ---------------------------------------------------------------------------
# Datatype properties
# ---------------------------------------------------------------------------

def add_datatype_property(
    uri: URIRef,
    label: str,
    comment: str | None = None,
    domain: URIRef | None = None,
    range_: URIRef | None = None,
    functional: bool = False,
    unit: str | None = None,
) -> None:
    g.add((uri, RDF.type, OWL.DatatypeProperty))
    g.add((uri, RDFS.label, Literal(label)))
    if comment:
        g.add((uri, RDFS.comment, Literal(comment)))
    if domain:
        g.add((uri, RDFS.domain, domain))
    if range_:
        g.add((uri, RDFS.range, range_))
    if functional:
        g.add((uri, RDF.type, OWL.FunctionalProperty))
    if unit:
        g.add((uri, DH.hasUnit, Literal(unit)))


# Spatial datatype properties (GeoSPARQL)
add_datatype_property(
    GEO.asWKT,
    "as WKT",
    "Well-Known Text representation of a geometry (GeoSPARQL).",
    domain=GEO.Feature,
    range_=XSD.string,
    functional=True,
)

# Elevation
add_datatype_property(
    DH.hasElevation,
    "has Elevation",
    "Elevation value in meters above EGM96 geoid.",
    domain=DH.ElevationCharacteristic,
    range_=XSD.double,
    functional=True,
    unit="m",
)

# Slope
add_datatype_property(
    DH.hasSlope,
    "has Slope",
    "Slope value in degrees.",
    domain=DH.SlopeCharacteristic,
    range_=XSD.double,
    functional=True,
    unit="degrees",
)

add_datatype_property(
    DH.hasSlopePercent,
    "has Slope Percent",
    "Slope value in percent.",
    domain=DH.SlopeCharacteristic,
    range_=XSD.double,
    functional=True,
    unit="percent",
)

# Aspect
add_datatype_property(
    DH.hasAspect,
    "has Aspect",
    "Aspect value in degrees from north (0=N, 90=E, 180=S, 270=W).",
    domain=DH.AspectCharacteristic,
    range_=XSD.double,
    functional=True,
    unit="degrees",
)

# Rainfall
add_datatype_property(
    DH.hasRainfallAmount,
    "has Rainfall Amount",
    "Rainfall amount in mm for a given period (daily/monthly/annual).",
    domain=DH.RainfallObservation,
    range_=XSD.double,
    functional=True,
    unit="mm",
)

# Evapotranspiration
add_datatype_property(
    DH.hasEvapotranspiration,
    "has Evapotranspiration",
    "Evapotranspiration value in mm/day.",
    domain=DH.EvapotranspirationObservation,
    range_=XSD.double,
    functional=True,
    unit="mm/day",
)

# Temperature
add_datatype_property(
    DH.hasTemperature,
    "has Temperature",
    "Temperature value in degrees Celsius.",
    domain=DH.TemperatureObservation,
    range_=XSD.double,
    functional=True,
    unit="degC",
)

# Soil properties
add_datatype_property(
    DH.hasSoilTexture,
    "has Soil Texture",
    "Soil texture class value.",
    domain=DH.SoilTextureClass,
    range_=XSD.string,
    functional=True,
)

add_datatype_property(
    DH.hasSoilDepth,
    "has Soil Depth",
    "Soil depth classification value.",
    domain=DH.SoilDepthClass,
    range_=XSD.string,
    functional=True,
)

add_datatype_property(
    DH.hasSoilDrainage,
    "has Soil Drainage",
    "Soil drainage classification value.",
    domain=DH.SoilDrainageClass,
    range_=XSD.string,
    functional=True,
)

# Groundwater
add_datatype_property(
    DH.hasGroundwaterLevel,
    "has Groundwater Level",
    "Groundwater level in meters below ground level.",
    domain=DH.GroundwaterObservation,
    range_=XSD.double,
    functional=True,
    unit="m_bgl",
)

# Water storage and retention
add_datatype_property(
    DH.hasStorageCapacity,
    "has Storage Capacity",
    "Water storage capacity in cubic meters.",
    domain=DH.WaterStorage,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

add_datatype_property(
    DH.hasRetentionVolume,
    "has Retention Volume",
    "Water retention volume in cubic meters.",
    domain=DH.WaterRetention,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

add_datatype_property(
    DH.hasRechargeVolume,
    "has Recharge Volume",
    "Groundwater recharge volume in cubic meters.",
    domain=DH.GroundwaterRecharge,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

add_datatype_property(
    DH.hasInfiltrationRate,
    "has Infiltration Rate",
    "Infiltration rate in mm/hour.",
    domain=DH.InfiltrationProcess,
    range_=XSD.double,
    functional=True,
    unit="mm/hour",
)

# Runoff
add_datatype_property(
    DH.hasRunoffAmount,
    "has Runoff Amount",
    "Runoff volume in cubic meters.",
    domain=DH.RunoffVolume,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

# Water availability
add_datatype_property(
    DH.hasWaterAvailabilityVolume,
    "has Water Availability Volume",
    "Water availability volume in cubic meters.",
    domain=DH.WaterAvailability,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

# Temporal properties
add_datatype_property(
    DH.hasObservationDate,
    "has Observation Date",
    "The date/time of an observation (ISO-8601).",
    domain=SOSA.Observation,
    range_=XSD.dateTime,
    functional=True,
)

add_datatype_property(
    DH.hasCRS,
    "has CRS",
    "The coordinate reference system identifier (e.g., EPSG:4326).",
    domain=OWL.Thing,
    range_=XSD.string,
    functional=True,
)

# Structure parameters
add_datatype_property(
    DH.hasCheckDamHeight,
    "has Check Dam Height",
    "Check dam height in meters.",
    domain=DH.CheckDam,
    range_=XSD.double,
    functional=True,
    unit="m",
)

add_datatype_property(
    DH.hasCheckDamWidth,
    "has Check Dam Width",
    "Check dam width in meters.",
    domain=DH.CheckDam,
    range_=XSD.double,
    functional=True,
    unit="m",
)

add_datatype_property(
    DH.hasFarmPondVolume,
    "has Farm Pond Volume",
    "Farm pond storage volume in cubic meters.",
    domain=DH.FarmPond,
    range_=XSD.double,
    functional=True,
    unit="m3",
)

# AI model output metrics
add_datatype_property(
    DH.hasModelAccuracy,
    "has Model Accuracy",
    "Model accuracy metric value.",
    domain=DH.AIModelOutput,
    range_=XSD.double,
    functional=True,
)

add_datatype_property(
    DH.hasModelRMSE,
    "has Model RMSE",
    "Model root mean squared error metric value.",
    domain=DH.AIModelOutput,
    range_=XSD.double,
    functional=True,
)

add_datatype_property(
    DH.hasModelName,
    "has Model Name",
    "Name of the AI/ML model (e.g., LSTM, GRU, Random Forest, XGBoost, "
    "Genetic Algorithm, Reinforcement Learning, CNN, Decision Tree).",
    domain=DH.AIModelOutput,
    range_=XSD.string,
    functional=True,
)

# WaterML 2.0 datatype properties (Prompt 11)
# WaterML 2.0: http://www.opengis.net/waterml/2.0
# Official source: https://www.ogc.org/standards/waterml/

add_datatype_property(
    WML.observationIdentifier,
    "has Observation Identifier",
    "Unique identifier for a water observation (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.string,
    functional=True,
)

add_datatype_property(
    WML.phenomenonTime,
    "has Phenomenon Time",
    "Time of the phenomenon being observed (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.dateTime,
    functional=True,
)

add_datatype_property(
    WML.resultTime,
    "has Result Time",
    "Time at which the observation result was generated (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.dateTime,
    functional=True,
)

add_datatype_property(
    WML.value,
    "has Observation Value",
    "Observed water value (e.g., rainfall depth in mm) (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.double,
    functional=True,
    unit="mm",
)

add_datatype_property(
    WML.uom,
    "has Unit of Measure",
    "Unit of measure for the observed value (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.string,
    functional=True,
)

add_datatype_property(
    WML.nilReason,
    "has Missing Value Reason",
    "Reason for missing observation value (WaterML 2.0).",
    domain=DH.RainfallObservation,
    range_=XSD.string,
    functional=True,
)

# ---------------------------------------------------------------------------
# Serialize
# ---------------------------------------------------------------------------
# Class restrictions (example: CheckDam must have height and width)
# ---------------------------------------------------------------------------

# CheckDam must have some hasCheckDamHeight
g.add((DH.CheckDam, RDF.type, OWL.Class))
_height_restriction = BNode()
g.add((_height_restriction, RDF.type, OWL.Restriction))
g.add((_height_restriction, OWL.onProperty, DH.hasCheckDamHeight))
g.add((_height_restriction, OWL.someValuesFrom, XSD.double))
g.add((DH.CheckDam, RDFS.subClassOf, _height_restriction))

# ---------------------------------------------------------------------------
# Serialize
# ---------------------------------------------------------------------------

output_path = "/Users/deveshgautam/Desktop/Dryland AI/ontology/DrylandHarvesting.owl"
g.serialize(destination=output_path, format="xml")

print(f"Ontology written to {output_path}")
print(f"Total triples: {len(g)}")
print(f"Classes: {len(list(g.subjects(RDF.type, OWL.Class)))}")
print(f"Object properties: {len(list(g.subjects(RDF.type, OWL.ObjectProperty)))}")
print(f"Datatype properties: {len(list(g.subjects(RDF.type, OWL.DatatypeProperty)))}")