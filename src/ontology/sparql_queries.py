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


def _sparql_escape(value: str) -> str:
    """Escape backslashes, double quotes, newlines and carriage returns
    for safe SPARQL string interpolation."""
    return (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )


def _validate_date(value: str, param_name: str) -> str:
    """Validate that *value* is an ISO-8601 date or date-time string.

    Returns the value unchanged when valid; raises ``ValueError`` otherwise.
    Dates are interpolated into SPARQL as xsd:dateTime literals, so they must
    be well-formed — they are never passed through raw.
    """
    from datetime import datetime

    if not isinstance(value, str):
        raise ValueError(f"{param_name} must be a string, got {type(value).__name__}")
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f", "%Y-%m-%d"):
        try:
            datetime.strptime(value, fmt)
            return value
        except ValueError:
            continue
    raise ValueError(
        f"{param_name} must be an ISO-8601 date or date-time "
        f"(YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS), got {value!r}"
    )


def _validate_number(value, param_name: str) -> str:
    """Validate that *value* is an int or float and return it as a string.

    Numbers are interpolated directly into SPARQL FILTER expressions, so they
    must be numeric — never a raw string that could inject SPARQL syntax.
    """
    if isinstance(value, bool):
        raise ValueError(f"{param_name} must be a number, got bool")
    if not isinstance(value, (int, float)):
        raise ValueError(
            f"{param_name} must be a number, got {type(value).__name__}"
        )
    return str(value)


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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if start_date:
            filter_clauses.append(f'?date >= "{_validate_date(start_date, "start_date")}"^^xsd:dateTime')
        if end_date:
            filter_clauses.append(f'?date <= "{_validate_date(end_date, "end_date")}"^^xsd:dateTime')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX sosa: <http://www.w3.org/ns/sosa/>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?obs ?date ?value ?unit ?station WHERE {{
            ?obs a dh:RainfallObservation ;
                 sosa:hasResult ?result ;
                 sosa:hasResultTime ?date ;
                 sosa:hasSimpleResult ?value ;
                 sosa:isMadeBySensor ?station .
            ?result sosa:hasSimpleResult ?value ;
                    sosa:hasUnit ?unit .
            OPTIONAL {{ ?obs dh:hasState ?state . }}
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if start_date:
            filter_clauses.append(f'?date >= "{_validate_date(start_date, "start_date")}"^^xsd:dateTime')
        if end_date:
            filter_clauses.append(f'?date <= "{_validate_date(end_date, "end_date")}"^^xsd:dateTime')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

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
            {filter_block}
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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if district:
            filter_clauses.append(f'?district = "{_sparql_escape(district)}"')
        if start_date:
            filter_clauses.append(f'?date >= "{_validate_date(start_date, "start_date")}"^^xsd:dateTime')
        if end_date:
            filter_clauses.append(f'?date <= "{_validate_date(end_date, "end_date")}"^^xsd:dateTime')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX sosa: <http://www.w3.org/ns/sosa/>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?obs ?date ?value ?unit ?station ?state ?district WHERE {{
            ?obs a dh:GroundwaterObservation ;
                 sosa:hasResult ?result ;
                 sosa:hasResultTime ?date ;
                 sosa:hasSimpleResult ?value ;
                 sosa:isMadeBySensor ?station .
            ?result sosa:hasSimpleResult ?value ;
                    sosa:hasUnit ?unit .
            ?station dh:hasState ?state ;
                     dh:hasDistrict ?district .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if soil_type:
            filter_clauses.append(f'?soilType = "{_sparql_escape(soil_type)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?soil ?soilType ?soilDepth ?soilDrainage ?state ?district WHERE {{
            ?soil a dh:SoilCharacteristic ;
                  dh:hasSoilTexture ?soilType ;
                  dh:hasSoilDepth ?soilDepth ;
                  dh:hasSoilDrainage ?soilDrainage ;
                  dh:hasState ?state ;
                  dh:hasDistrict ?district .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if land_use_type:
            filter_clauses.append(f'?landUseType = "{_sparql_escape(land_use_type)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?landUse ?landUseType ?state ?district WHERE {{
            ?landUse a dh:LandUseCategory ;
                     dh:hasLandUseCategory ?landUseType ;
                     dh:hasState ?state ;
                     dh:hasDistrict ?district .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if min_elevation is not None:
            filter_clauses.append(f'?value >= {_validate_number(min_elevation, "min_elevation")}')
        if max_elevation is not None:
            filter_clauses.append(f'?value <= {_validate_number(max_elevation, "max_elevation")}')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?elevation ?value ?state ?district WHERE {{
            ?elevation a dh:ElevationCharacteristic ;
                       dh:hasElevation ?value ;
                       dh:hasState ?state ;
                       dh:hasDistrict ?district .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')
        if watershed:
            filter_clauses.append(f'?catchment = "{_sparql_escape(watershed)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?dam ?height ?width ?state ?catchment WHERE {{
            ?dam a dh:CheckDam ;
                 dh:hasCheckDamHeight ?height ;
                 dh:hasCheckDamWidth ?width ;
                 dh:hasState ?state ;
                 dh:hasCatchment ?catchment .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if state:
            filter_clauses.append(f'?state = "{_sparql_escape(state)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?pond ?volume ?state WHERE {{
            ?pond a dh:FarmPond ;
                  dh:hasFarmPondVolume ?volume ;
                  dh:hasState ?state .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if scenario_type:
            filter_clauses.append(f'?scenarioType = "{_sparql_escape(scenario_type)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?scenario ?scenarioType WHERE {{
            ?scenario a dh:SimulationScenario ;
                      dh:hasScenarioType ?scenarioType .
            {filter_block}
        }}
        """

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
        filter_clauses: list[str] = []
        if model_name:
            filter_clauses.append(f'?modelName = "{_sparql_escape(model_name)}"')

        filter_block = ""
        if filter_clauses:
            filter_block = "FILTER(" + " && ".join(filter_clauses) + ")\n"

        query = f"""
        PREFIX dh: <http://dryland-water-harvesting.org/ontology#>
        PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

        SELECT ?model ?modelName ?accuracy ?rmse WHERE {{
            ?model a dh:AIModelOutput ;
                   dh:hasModelName ?modelName ;
                   dh:hasModelAccuracy ?accuracy ;
                   dh:hasModelRMSE ?rmse .
            {filter_block}
        }}
        """

        if limit:
            query += f"\nLIMIT {limit}"

        return self.kg.query_as_dict(query)
