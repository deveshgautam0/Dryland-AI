#!/usr/bin/env python3
"""
Knowledge graph module for the Dryland Water Harvesting project.

Provides a KnowledgeGraph class for managing RDF graphs using rdflib.
Supports loading ontologies, adding triples, SPARQL queries, serialization,
and dataset metadata management.

All raw data is kept unchanged - the knowledge graph is a derived/generated
representation built from raw data sources.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef

from src.preprocessing.common_pipeline import DataCategory
from src.utils.metadata import DatasetMetadata, utc_now_iso

_SUPPORTED_SERIALIZE_FORMATS = {"xml", "n3", "nt", "turtle", "json-ld"}

_ONTOLOGY_CANDIDATES = [
    Path("ontology/DrylandHarvesting.owl"),
    Path(__file__).resolve().parent.parent.parent / "ontology" / "DrylandHarvesting.owl",
]


class KnowledgeGraphError(Exception):
    """Base exception for knowledge graph errors."""
    pass


class KnowledgeGraph:
    """
    Manages an RDF graph for the Dryland Water Harvesting project.

    Provides methods to load ontologies, add triples, query via SPARQL,
    serialize to various formats, and manage dataset metadata.

    Parameters
    ----------
    output_dir : str or Path, optional
        Directory for output files. Defaults to data/outputs/knowledge_graph.
    """

    def __init__(self, output_dir: str | Path | None = None) -> None:
        self.graph = Graph()
        self.output_dir = Path(output_dir) if output_dir else Path("data/outputs/knowledge_graph")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = self.output_dir

        self._is_closed = False

        # Bind common namespaces
        self.graph.bind("dh", Namespace("http://dryland-water-harvesting.org/ontology#"))
        self.graph.bind("sweet", Namespace("http://sweetontology.net/"))
        self.graph.bind("sweet-phen-pc", Namespace("http://sweetontology.net/phenPlanetClimate/"))
        self.graph.bind("sweet-phen-atmo-pc", Namespace("http://sweetontology.net/phenAtmoPrecipitation/"))
        self.graph.bind("sweet-matr-water", Namespace("http://sweetontology.net/matrWater/"))
        self.graph.bind("sweet-realm-hydro", Namespace("http://sweetontology.net/realmHydro/"))
        self.graph.bind("sweet-realm", Namespace("http://sweetontology.net/realm/"))
        self.graph.bind("geo", Namespace("http://www.opengis.net/ont/geosparql#"))
        self.graph.bind("ssn", Namespace("http://www.w3.org/ns/ssn/"))
        self.graph.bind("sosa", Namespace("http://www.w3.org/ns/sosa/"))
        self.graph.bind("agrif", Namespace("http://aims.fao.org/aos/agrontology#"))
        self.graph.bind("wml", Namespace("http://www.opengis.net/waterml/2.0"))
        self.graph.bind("time", Namespace("http://www.w3.org/2006/time#"))

        # Load the project ontology if available
        self._load_ontology_if_available()

    def _load_ontology_if_available(self) -> None:
        """Load the project ontology from disk if it exists."""
        for candidate in _ONTOLOGY_CANDIDATES:
            if candidate.exists():
                try:
                    self.graph.parse(str(candidate), format="xml")
                    return
                except Exception:
                    continue

    def _check_closed(self) -> None:
        """Raise KnowledgeGraphError if the graph is closed."""
        if self._is_closed:
            raise KnowledgeGraphError("Knowledge graph is closed")

    @property
    def is_closed(self) -> bool:
        """Return True if the knowledge graph has been closed."""
        return self._is_closed

    def close(self) -> None:
        """Close the knowledge graph, preventing further mutations or queries."""
        self._is_closed = True
        self.graph = Graph()

    def load_ontology(self, ontology_path: str | Path) -> None:
        """Load an ontology file into the graph.

        Parameters
        ----------
        file_path : str or Path
            Path to the ontology file (e.g., DrylandHarvesting.owl).

        Raises
        ------
        KnowledgeGraphError
            If the file cannot be loaded.
        """
        try:
            self.graph.parse(str(ontology_path), format="xml")
        except Exception as exc:
            raise KnowledgeGraphError(
                f"Failed to load ontology from {ontology_path}: {exc}"
            ) from exc

    def add_triple(
        self,
        subject: URIRef,
        predicate: URIRef,
        object: URIRef | Literal,
    ) -> None:
        """Add a triple to the graph.

        Parameters
        ----------
        subject : URIRef
            Subject of the triple.
        predicate : URIRef
            Predicate of the triple.
        object : URIRef or Literal
            Object of the triple.
        """
        self._check_closed()
        self.graph.add((subject, predicate, object))

    def add_triples(
        self,
        triples: list[tuple[URIRef, URIRef, URIRef | Literal]],
    ) -> None:
        """Add multiple triples to the graph.

        Parameters
        ----------
        triples : list of tuples
            List of (subject, predicate, object) triples.
        """
        self._check_closed()
        for triple in triples:
            self.add_triple(triple[0], triple[1], triple[2])

    def query(
        self,
        sparql_query: str,
        initNs: dict[str, Namespace] | None = None,
    ):
        """Execute a SPARQL query against the graph.

        Parameters
        ----------
        sparql_query : str
            SPARQL query string.
        initNs : dict of str to Namespace, optional
            Additional namespace bindings for the query.

        Returns
        -------
        rdflib.query.Result
            Query result.
        """
        self._check_closed()
        return self.graph.query(sparql_query, initNs=initNs)

    def query_as_dict(
        self,
        sparql_query: str,
        initNs: dict[str, Namespace] | None = None,
    ) -> list[dict[str, Any]]:
        """Execute a SPARQL query and return results as list of dicts.

        Parameters
        ----------
        sparql_query : str
            SPARQL query string.
        initNs : dict of str to Namespace, optional
            Additional namespace bindings.

        Returns
        -------
        list of dict
            List of result bindings.
        """
        results = self.query(sparql_query, initNs=initNs)
        return [
            {str(var): result[var] for var in results.vars}
            for result in results
        ]

    def serialize(
        self,
        format: str = "xml",
        destination: str | Path | None = None,
        filename: str | Path | None = None,
    ) -> str | bytes | None:
        """Serialize the graph to a file or string.

        Parameters
        ----------
        format : str
            Serialization format (xml, n3, nt, turtle, json-ld).
        destination : str or Path, optional
            Output file path. If None, returns the serialized string.
        filename : str or Path, optional
            Alias for destination. Takes precedence if both are given.

        Returns
        -------
        str or bytes or None
            Serialized data if destination is None.

        Raises
        ------
        ValueError
            If the format is not supported.
        """
        if format not in _SUPPORTED_SERIALIZE_FORMATS:
            raise ValueError(f"Unsupported format: {format}")
        out_path = filename if filename is not None else destination
        return self.graph.serialize(destination=out_path, format=format)

    def save_metadata(
        self,
        file_path: str | Path,
        metadata: DatasetMetadata,
    ) -> Path:
        """Save metadata alongside a dataset file.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        metadata : DatasetMetadata
            Metadata to save.

        Returns
        -------
        Path
            Path to the written metadata file.
        """
        meta_path = Path(file_path).with_suffix(
            Path(file_path).suffix + ".meta.json"
        )
        meta_path.write_text(metadata.to_json(), encoding="utf-8")
        return meta_path

    def get_datasets(self) -> dict[str, DatasetMetadata]:
        """Get all dataset metadata registered in the graph.

        Returns
        -------
        dict of str to DatasetMetadata
            Dictionary mapping dataset names to metadata records.
        """
        # This would require storing metadata in the graph or a separate registry
        # For now, return empty dict - metadata is stored alongside files
        return {}

    def clear_graph(self) -> None:
        """Remove all triples from the graph."""
        self.graph = Graph()
        # Re-bind namespaces
        self.graph.bind("dh", Namespace("http://dryland-water-harvesting.org/ontology#"))
        self.graph.bind("sweet", Namespace("http://sweetontology.net/"))
        self.graph.bind("sweet-phen-pc", Namespace("http://sweetontology.net/phenPlanetClimate/"))
        self.graph.bind("sweet-phen-atmo-pc", Namespace("http://sweetontology.net/phenAtmoPrecipitation/"))
        self.graph.bind("sweet-matr-water", Namespace("http://sweetontology.net/matrWater/"))
        self.graph.bind("sweet-realm-hydro", Namespace("http://sweetontology.net/realmHydro/"))
        self.graph.bind("sweet-realm", Namespace("http://sweetontology.net/realm/"))
        self.graph.bind("geo", Namespace("http://www.opengis.net/ont/geosparql#"))
        self.graph.bind("ssn", Namespace("http://www.w3.org/ns/ssn/"))
        self.graph.bind("sosa", Namespace("http://www.w3.org/ns/sosa/"))
        self.graph.bind("agrif", Namespace("http://aims.fao.org/aos/agrontology#"))
        self.graph.bind("wml", Namespace("http://www.opengis.net/waterml/2.0"))
        self.graph.bind("time", Namespace("http://www.w3.org/2006/time/"))

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir

    def get_subjects(
        self,
        predicate: URIRef | None = None,
        obj: URIRef | Literal | None = None,
    ) -> list[URIRef]:
        """Get all subjects matching predicate and/or object.

        Parameters
        ----------
        predicate : URIRef, optional
            Predicate to filter by.
        obj : URIRef or Literal, optional
            Object to filter by.

        Returns
        -------
        list of URIRef
            List of subject URIs matching the criteria.
        """
        results = []
        for s, p, o in self.graph.triples((None, predicate, obj)):
            results.append(s)
        return results

    def get_objects(
        self,
        subject: URIRef | None = None,
        predicate: URIRef | None = None,
    ) -> list[URIRef | Literal]:
        """Get all objects matching subject and/or predicate.

        Parameters
        ----------
        subject : URIRef, optional
            Subject to filter by.
        predicate : URIRef, optional
            Predicate to filter by.

        Returns
        -------
        list of URIRef or Literal
            List of object values matching the criteria.
        """
        results = []
        for s, p, o in self.graph.triples((subject, predicate, None)):
            results.append(o)
        return results

    def get_predicates(
        self,
        subject: URIRef | None = None,
        object: URIRef | Literal | None = None,
    ) -> list[URIRef]:
        """Get all predicates matching subject and/or object.

        Parameters
        ----------
        subject : URIRef, optional
            Subject to filter by.
        object : URIRef or Literal, optional
            Object to filter by.

        Returns
        -------
        list of URIRef
            List of predicate URIs matching the criteria.
        """
        results = []
        for s, p, o in self.graph.triples((subject, None, object)):
            results.append(p)
        return results

    def validate_graph(self) -> dict[str, Any]:
        """Validate the ontology graph structure.

        Returns
        -------
        dict
            Validation results including counts of classes, properties,
            individuals, and any issues found.
        """
        classes = list(self.graph.subjects(RDF.type, OWL.Class))
        object_properties = list(self.graph.subjects(RDF.type, OWL.ObjectProperty))
        datatype_properties = list(self.graph.subjects(RDF.type, OWL.DatatypeProperty))
        individuals = list(self.graph.subjects(RDF.type, OWL.NamedIndividual))

        return {
            "classes": len(classes),
            "object_properties": len(object_properties),
            "datatype_properties": len(datatype_properties),
            "individuals": len(individuals),
            "total_triples": len(self.graph),
        }

    def create_metadata(
        self,
        file_path: str | Path,
        source: str,
        dataset_name: str,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a dataset file.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        source : str
            Original data source name.
        dataset_name : str
            Name of the dataset.

        Returns
        -------
        DatasetMetadata
            The created metadata record.
        """
        return DatasetMetadata(
            source=source,
            download_date=utc_now_iso(),
            format=Path(file_path).suffix.lstrip(".") or "unknown",
            file_path=str(file_path),
            notes=f"Dataset: {dataset_name}",
        )

    def is_synthetic(self, df: Any = None) -> bool:
        """Check if data is marked as synthetic.

        Parameters
        ----------
        df : any, optional
            Object to check. If None, returns False. Otherwise checks
            ``obj.attrs.get("data_category") == "synthetic"``.

        Returns
        -------
        bool
            True if the object is marked as synthetic.
        """
        if df is None:
            return False
        return getattr(df, "attrs", {}).get("data_category") == DataCategory.SYNTHETIC

    @staticmethod
    def mark_synthetic(df: Any = None, notes: str = "Synthetic test fixture") -> Any:
        """Mark data as synthetic test data.

        Parameters
        ----------
        df : any, optional
            Object to mark. If None, returns a simple object with
            ``attrs["data_category"] == "synthetic"``.
        notes : str
            Explanatory notes.

        Returns
        -------
        any
            The marked object, or a simple marker object if df is None.
        """
        if df is None:

            class _SyntheticMarker:
                attrs = {
                    "data_category": DataCategory.SYNTHETIC,
                    "synthetic_notes": f"{notes} — NOT research observations",
                    "source": "synthetic_test_fixture",
                }

            return _SyntheticMarker()

        df.attrs["data_category"] = DataCategory.SYNTHETIC
        df.attrs["synthetic_notes"] = f"{notes} — NOT research observations"
        df.attrs["source"] = "synthetic_test_fixture"
        return df