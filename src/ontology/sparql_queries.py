#!/usr/bin/env python3
"""
SPARQL query module for the Dryland Water Harvesting knowledge graph.

Provides pre-built SPARQL queries for querying the knowledge graph across
all data domains:

- Rainfall observations (IMD)
- Evapotranspiration observations (NASA POWER)
- Soil characteristics (NBSS&LUP)
- Land use categories (Bhuvan NRSC)
- Elevation and terrain (SRTM DEM)
- Groundwater levels (CGWB)
- Water-harvesting structures (check dams, farm ponds)
- Simulation results
- Model outputs

All queries use the DrylandHarvesting ontology namespace (dh:) and reference
external vocabularies (SWEET, GeoSPARQL, SSN/SOSA, AGRIF, WaterML) as defined
in the ontology.

Usage:
    from src.ontology.sparql_queries import SPARQLQueryEngine
    from src.data_acquisition.knowledge_graph import KnowledgeGraph

    kg = KnowledgeGraph()
    engine = SPARQLQueryEngine(kg)

    # Get all rainfall observations
    results = engine.get_rainfall_observations()

    # Get groundwater observations for a specific state
    results = engine.get_groundwater_observations(state="RAJASTHAN")

    # Get check dams in a watershed
    results = engine.get_check_dams(catchment_uri=some_catchment_uri)

    # Custom SPARQL query
    results = engine.query_custom(sparql_query)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rdflib import Graph, Namespace, URIRef

from src.ontology.knowledge_graph import KnowledgeGraph, KnowledgeGraphError

# Namespaces
DH = Namespace("http://dryland-water-harvesting.org/ontology#")
SWEET = Namespace("http://sweetontology.net/")
SWEET_PHEN_PC = Namespace("http://sweetontology.net/phenPlanetClimate/")
SWEET_PHEN_ATMO_PC = Namespace("http://sweetontology.net/phenAtmoPrecipitation/")
SWEET_MATR_WATER = Namespace("http://sweetontology.net/matrWater/")
SWEET_REALM_HYDRO = Namespace("http://sweetontology.net/realmHydro/")
SWEET_REALM = Namespace("http://sweetontology.net/realm/")

GEO = Namespace("http://www.opengis.net/ont/geosparql#")
GEO_FUNC = Namespace("http://www.opengis.net/ont/geosparql/function#")

SSN = Namespace("http://www.w3.org/ns/ssn/")
SOSA = Namespace("http://www.w3.org/ns/sosa/")

AGRIF = Namespace("http://aims.fao.org/aos/agrontology#")
WML = Namespace("http://www.opengis.net/waterml/2.0")

TIME = Namespace("http://www.w3.org/2006/time#")


class SPARQLQueryError(Exception):
    """Base exception for SPARQL query errors."""
    pass


class SPARQLQueryEngine:
    """
    SPARQL query engine for the DrylandWaterHarvesting knowledge graph.

    Provides pre-built SPARQL queries for querying knowledge graph data
    across all data domains. Also supports custom SPARQL queries.

    Parameters
    ----------
    knowledge_graph : KnowledgeGraph
        Knowledge graph instance to query against.
    """

    def __init__(self, knowledge_graph: KnowledgeGraph) -> None:
        self.kg = knowledge_graph
        self.graph = knowledge_graph.graph

    # ------------------------------------------------------------------
    # Rainfall queries (IMD)
    # ---------------------------------------------------------------------------

    def get_rainfall_observations(
        self,
        state: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query rainfall observations from IMD.

        Parameters
        ----------
        state : str, optional
            Filter by state name (e.g., "RAJASTHAN").
        start_date : str, optional
            Start date in ISO format (YYYY-MM-DD).
        end_date : str, optional
            End date in ISO format (YYYY-MM-DD).
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of observation results with keys: observation, date,
            value, unit, station.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX sosa: <http://www.w3.org/ns/sosa/>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?obs ?date ?value ?unit ?station WHERE {
            ?obs a dh:RainfallObservation ;
                 sosa:hasResult ?result ;
                 sosa:hasResultTime ?date ;
                 sosa:hasSimpleResult ?value ;
                 sosa:isMadeBySensor ?station .
            ?result sosa:hasSimpleResult ?value ;
                    sosa:hasUnit ?unit .
            FILTER(!bound(?state) || ?state dh:hasStateName ?stateName)
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if start_date:
            filter_clauses.append(f'?date >= "{start_date}"^^xsd:dateTime')
        if end_date:
            filter_clauses.append(f'?date <= "{end_date}"^^xsd:dateTime')

        if filter_clauses:
            query = query.replace(
                "?obs sosa:isMadeBySensor ?station .",
                f"?obs sosa:isMadeBySensor ?station .\n" +
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    def get_rainfall_by_station(
        self,
        station_uri: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[dict[str, Any]]:
        """Query rainfall observations for a specific station.

        Parameters
        ----------
        station_uri : str
            URI of the station.
        start_date : str, optional
            Start date in ISO format.
        end_date : str, optional
            End date in ISO format.

        Returns
        -------
        list of dict
            List of observation results.
        """
        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX sosa: <http://www.w3.org/ns/sosa/>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?date ?value ?unit WHERE {{
            ?obs a dh:RainfallObservation ;
                 sosa:hasResult ?result ;
                 sosa:hasResultTime ?date ;
                 sosa:hasSimpleResult ?value .
            ?result sosa:hasSimpleResult ?value ;
                    sosa:hasUnit ?unit .
            ?obs sosa:isMadeBySensor <{station_uri}> .
            FILTER(?date >= "{start_date}"^^xsd:dateTime && ?date <= "{end_date}"^^xsd:dateTime)
        }}
        ORDER BY ?date
        """
        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Groundwater observations queries (CGWB)
    # ---------------------------------------------------------------------------

    def get_groundwater_observations(
        self,
        state: str | None = None,
        district: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query groundwater level observations from CGWB.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        district : str, optional
            Filter by district name.
        start_date : str, optional
            Start date in ISO format.
        end_date : str, optional
            End date in ISO format.
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of observation results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX sosa: <http://www.w3.org/ns/sosa/>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?obs ?date ?value ?unit ?station ?state ?district WHERE {
            ?obs a dh:GroundwaterObservation ;
                 sosa:hasResult ?result ;
                 sosa:hasResultTime ?date ;
                 sosa:hasSimpleResult ?value ;
                 sosa:isMadeBySensor ?station .
            ?result sosa:hasSimpleResult ?value ;
                    sosa:hasUnit ?unit .
            ?station dh:hasState ?state ;
                     dh:hasDistrict ?district .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
            FILTER(!bound(?district) || ?district dh:hasName ?districtName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if district:
            filter_clauses.append(f'?district dh:hasName "{district}"')
        if start_date:
            filter_clauses.append(f'?date >= "{start_date}"^^xsd:dateTime')
        if end_date:
            filter_clauses.append(f'?date <= "{end_date}"^^xsd:dateTime')

        if filter_clauses:
            query = query.replace(
                "?station dh:hasState ?state ;\n                     dh:hasDistrict ?district .",
                "?station dh:hasState ?state ;\n                     dh:hasDistrict ?district .\nFILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Soil data queries (NBSS&LUP)
    # ---------------------------------------------------------------------------

    def get_soil_characteristics(
        self,
        state: str | None = None,
        soil_type: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query soil characteristics from NBSS&LUP.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        soil_type : str, optional
            Filter by soil type (e.g., "Sandy", "Loamy", "Clayey").
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of soil characteristic results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?soil ?soilType ?soilDepth ?soilDrainage ?state ?district WHERE {
            ?soil a dh:SoilCharacteristic ;
                  dh:hasSoilTexture ?soilType ;
                  dh:hasSoilDepth ?soilDepth ;
                  dh:hasSoilDrainage ?soilDrainage ;
                  dh:hasState ?state ;
                  dh:hasDistrict ?district .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
            FILTER(!bound(?soilType) || ?soilType dh:hasName ?soilTypeName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if soil_type:
            filter_clauses.append(f'?soilType dh:hasName "{soil_type}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?state) || ?state dh:hasName ?stateName)\n"
                "FILTER(!bound(?soilType) || ?soilType dh:hasName ?soilTypeName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Land use queries (Bhuvan NRSC)
    # ---------------------------------------------------------------------------

    def get_land_use_categories(
        self,
        state: str | None = None,
        land_use_type: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query land use categories from Bhuvan NRSC.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        land_use_type : str, optional
            Filter by land use type.
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of land use results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?landUse ?landUseType ?state ?district WHERE {
            ?landUse a dh:LandUseCategory ;
                     dh:hasLandUseCategory ?landUseType ;
                     dh:hasState ?state ;
                     dh:hasDistrict ?district .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
            FILTER(!bound(?landUseType) || ?landUseType dh:hasName ?landUseTypeName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if land_use_type:
            filter_clauses.append(f'?landUseType dh:hasName "{land_use_type}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?state) || ?state dh:hasName ?stateName)\n"
                "FILTER(!bound(?landUseType) || ?landUseType dh:hasName ?landUseTypeName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Elevation and terrain queries (SRTM DEM)
    # ---------------------------------------------------------------------------

    def get_elevation_data(
        self,
        state: str | None = None,
        min_elevation: float | None = None,
        max_elevation: float | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query elevation data from SRTM DEM.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        min_elevation : float, optional
            Minimum elevation in meters.
        max_elevation : float, optional
            Maximum elevation in meters.
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of elevation results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?elevation ?value ?state ?district WHERE {
            ?elevation a dh:ElevationCharacteristic ;
                       dh:hasElevation ?value ;
                       dh:hasState ?state ;
                       dh:hasDistrict ?district .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if min_elevation is not None:
            filter_clauses.append(f'?value >= {min_elevation}')
        if max_elevation is not None:
            filter_clauses.append(f'?value <= {max_elevation}')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?state) || ?state dh:hasName ?stateName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Water-harvesting structure queries
    # ---------------------------------------------------------------------------

    def get_check_dams(
        self,
        state: str | None = None,
        watershed: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query check dam structures.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        watershed : str, optional
            Filter by watershed name.
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of check dam results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?dam ?height ?width ?state ?catchment WHERE {
            ?dam a dh:CheckDam ;
                 dh:hasCheckDamHeight ?height ;
                 dh:hasCheckDamWidth ?width ;
                 dh:hasState ?state ;
                 dh:hasCatchment ?catchment .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')
        if watershed:
            filter_clauses.append(f'?catchment dh:hasName "{watershed}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?state) || ?state dh:hasName ?stateName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    def get_farm_ponds(
        self,
        state: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query farm pond structures.

        Parameters
        ----------
        state : str, optional
            Filter by state name.
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of farm pond results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?pond ?volume ?state WHERE {
            ?pond a dh:FarmPond ;
                  dh:hasFarmPondVolume ?volume ;
                  dh:hasState ?state .
            FILTER(!bound(?state) || ?state dh:hasName ?stateName)
        }}
        """
        filter_clauses = []
        if state:
            filter_clauses.append(f'?state dh:hasName "{state}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?state) || ?state dh:hasName ?stateName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    # ------------------------------------------------------------------
    # Simulation queries
    # ---------------------------------------------------------------------------

    def get_simulation_scenarios(
        self,
        scenario_type: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query simulation scenarios.

        Parameters
        ----------
        scenario_type : str, optional
            Filter by scenario type ("seasonal" or "annual").
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of simulation scenario results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?scenario ?scenarioType WHERE {
            ?scenario a dh:SimulationScenario ;
                      dh:hasScenarioType ?scenarioType .
            FILTER(!bound(?scenarioType) || ?scenarioType dh:hasName ?scenarioTypeName)
        }}
        """
        filter_clauses = []
        if scenario_type:
            filter_clauses.append(f'?scenarioType dh:hasName "{scenario_type}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?scenarioType) || ?scenarioType dh:hasName ?scenarioTypeName)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)

    def get_ai_model_outputs(
        self,
        model_name: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Query AI model outputs.

        Parameters
        ----------
        model_name : str, optional
            Filter by model name (e.g., "LSTM", "GRU", "Random Forest").
        limit : int, optional
            Maximum number of results.

        Returns
        -------
        list of dict
            List of model output results.
        """
        query = """
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?model ?modelName ?accuracy ?rmse WHERE {
            ?model a dh:AIModelOutput ;
                   dh:hasModelName ?modelName ;
                   dh:hasModelAccuracy ?accuracy ;
                   dh:hasModelRMSE ?rmse .
            FILTER(!bound(?modelName) || ?modelName dh:hasName ?modelNameValue)
        }}
        """
        filter_clauses = []
        if model_name:
            filter_clauses.append(f'?modelName dh:hasName "{model_name}"')

        if filter_clauses:
            query = query.replace(
                "FILTER(!bound(?modelName) || ?modelName dh:hasName ?modelNameValue)",
                "FILTER(" + " && ".join(filter_clauses) + ")"
            )

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)
