"""Export module for the Dryland Water Harvesting project.

Exports simulation results, optimisation results, and reports in multiple
formats: CSV, GeoJSON, GeoTIFF, RDF, and PDF. All exports preserve column
names, units, CRS and spatial metadata, timestamps, dataset provenance,
and simulation/model identifiers.

All exported data is clearly marked as simulated test fixture data — never
presented as real observations.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import csv
import io
import json
import logging

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_bounds
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef

from src.utils.logging_config import get_logger

logger = get_logger(__name__)

# RDF namespaces
DH = Namespace("http://dryland-water-harvesting.org/ontology#")
SOSA = Namespace("http://www.w3.org/ns/sosa/")
SSN = Namespace("http://www.w3.org/ns/ssn/")


class DataExporter:
    """Exports simulation results, optimisation results, and reports in
    multiple formats: CSV, GeoJSON, GeoTIFF, RDF, and PDF.

    All exports preserve:
    - Column names
    - Units
    - CRS and spatial metadata where relevant
    - Observation timestamps
    - Dataset provenance
    - Simulation and model identifiers
    """

    def __init__(self, output_dir: str | Path | None = None) -> None:
        self.output_dir = Path(output_dir) if output_dir else Path(
            "data/generated/exports"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = get_logger(__name__)

    # ------------------------------------------------------------------
    # CSV export
    # ------------------------------------------------------------------

    def export_csv(
        self,
        data: list[dict[str, Any]],
        filename: str,
        include_metadata: bool = True,
    ) -> Path:
        """Export tabular data to CSV format.

        Parameters
        ----------
        data : list of dict
            Tabular data to export.
        filename : str
            Output filename (.csv extension added if missing).
        include_metadata : bool
            Whether to include provenance metadata as a comment header.

        Returns
        -------
        Path
            Path to the exported CSV file.
        """
        out_path = self.output_dir / self._ensure_extension(filename, ".csv")

        if not data:
            # Write header-only CSV
            out_path.write_text("", encoding="utf-8")
            self.logger.warning("Exported empty CSV: %s", out_path)
            return out_path

        fieldnames = list(data[0].keys())

        with open(out_path, "w", newline="", encoding="utf-8") as f:
            if include_metadata:
                f.write("# Provenance: synthetic_test_fixture\n")
                f.write(
                    "# Is simulated: True\n"
                )
                f.write(
                    "# Export timestamp: "
                    + datetime.now(timezone.utc).isoformat()
                    + "\n"
                )
                f.write("#\n")

            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for row in data:
                writer.writerow(row)

        self.logger.info("Exported CSV: %s (%d rows)", out_path, len(data))
        return out_path

    # ------------------------------------------------------------------
    # GeoJSON export
    # ------------------------------------------------------------------

    def export_geojson(
        self,
        features: list[dict[str, Any]],
        filename: str,
        crs: str = "EPSG:4326",
    ) -> Path:
        """Export vector data as GeoJSON.

        Parameters
        ----------
        features : list of dict
            GeoJSON feature dictionaries with 'geometry' and 'properties'.
        filename : str
            Output filename (.geojson extension added if missing).
        crs : str
            Coordinate reference system (default: EPSG:4326).

        Returns
        -------
        Path
            Path to the exported GeoJSON file.
        """
        out_path = self.output_dir / self._ensure_extension(filename, ".geojson")

        geojson = {
            "type": "FeatureCollection",
            "crs": {
                "type": "name",
                "properties": {"name": crs},
            },
            "features": features,
            "metadata": {
                "provenance": "synthetic_test_fixture",
                "is_simulated": True,
                "export_timestamp": datetime.now(timezone.utc).isoformat(),
                "crs": crs,
            },
        }

        out_path.write_text(
            json.dumps(geojson, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        self.logger.info(
            "Exported GeoJSON: %s (%d features)", out_path, len(features)
        )
        return out_path

    def export_points_as_geojson(
        self,
        points: list[dict[str, Any]],
        filename: str,
        crs: str = "EPSG:4326",
    ) -> Path:
        """Export point data (e.g., groundwater observations, structures)
        as GeoJSON.

        Parameters
        ----------
        points : list of dict
            Point data with 'longitude', 'latitude', and properties.
        filename : str
            Output filename.
        crs : str
            Coordinate reference system.

        Returns
        -------
        Path
            Path to the exported GeoJSON file.
        """
        features = []
        for point in points:
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [
                        point.get("longitude", 0.0),
                        point.get("latitude", 0.0),
                    ],
                },
                "properties": {
                    k: v
                    for k, v in point.items()
                    if k not in ("longitude", "latitude")
                },
            }
            features.append(feature)

        return self.export_geojson(features, filename, crs=crs)

    # ------------------------------------------------------------------
    # GeoTIFF export
    # ------------------------------------------------------------------

    def export_geotiff(
        self,
        data: np.ndarray,
        transform: Any,
        crs: str,
        filename: str,
        nodata: float | None = None,
        units: str | None = None,
        provenance: str = "synthetic_test_fixture",
        dtype: str = "float32",
    ) -> Path:
        """Export a numpy array as a georeferenced GeoTIFF.

        Missing values are written as NoData (never mapped to zero).
        CRS, units, and provenance are embedded in TIFF tags.

        Parameters
        ----------
        data : np.ndarray
            2D numpy array of raster values.
        transform : rasterio.Affine or list of 6
            Affine transform mapping pixel coordinates to CRS coordinates.
        crs : str
            Coordinate reference system (e.g., "EPSG:4326").
        filename : str
            Output filename (.tif extension added if missing).
        nodata : float, optional
            NoData value. If None, NaN is used for float arrays.
        units : str, optional
            Physical units of raster values.
        provenance : str
            Data provenance label.
        dtype : str
            Output data type (default: "float32").

        Returns
        -------
        Path
            Path to the exported GeoTIFF file.
        """
        out_path = self.output_dir / self._ensure_extension(filename, ".tif")

        # Ensure data is 2D
        if data.ndim != 2:
            raise ValueError(
                f"Expected 2D array, got {data.ndim}D array"
            )

        # Determine nodata value
        if nodata is None:
            if np.issubdtype(data.dtype, np.floating):
                nodata = np.nan
            else:
                nodata = -9999.0

        # Prepare array: replace NaN/inf with nodata for non-float types
        arr = data.astype(dtype)
        if np.issubdtype(arr.dtype, np.floating):
            arr = np.where(np.isnan(arr), nodata, arr)
            arr = np.where(np.isinf(arr), nodata, arr)
        else:
            arr = np.where(arr == nodata, nodata, arr)

        # Convert transform if it's a list
        if isinstance(transform, (list, tuple)):
            transform = from_bounds(*transform)

        # Write GeoTIFF
        crs_obj = rasterio.crs.CRS.from_string(crs)
        height, width = arr.shape

        with rasterio.open(
            out_path,
            "w",
            driver="GTiff",
            height=height,
            width=width,
            count=1,
            dtype=dtype,
            crs=crs_obj,
            transform=transform,
            nodata=nodata,
        ) as dst:
            dst.write(arr, 1)

            # Embed metadata tags
            tags = {
                "provenance": provenance,
                "is_simulated": "true",
                "not_field_validated": "true",
                "export_timestamp": datetime.now(timezone.utc).isoformat(),
            }
            if units:
                tags["units"] = units
            dst.update_tags(1, **tags)

        self.logger.info(
            "Exported GeoTIFF: %s (crs=%s, nodata=%s, units=%s)",
            out_path,
            crs,
            nodata,
            units,
        )
        return out_path

    # ------------------------------------------------------------------
    # RDF export
    # ------------------------------------------------------------------

    def export_rdf(
        self,
        triples: list[tuple[str, str, str]],
        filename: str,
        format: str = "turtle",
    ) -> Path:
        """Export RDF triples to a file.

        Parameters
        ----------
        triples : list of tuple
            List of (subject, predicate, object) URI/literal triples.
        filename : str
            Output filename (.ttl, .rdf, or .n3 extension).
        format : str
            Serialization format: "turtle", "xml", "n3", or "nt".

        Returns
        -------
        Path
            Path to the exported RDF file.
        """
        out_path = self.output_dir / self._ensure_extension(filename, ".ttl")

        g = Graph()
        for subject, predicate, obj in triples:
            g.add((URIRef(subject), URIRef(predicate), Literal(obj)))

        g.serialize(destination=str(out_path), format=format)

        self.logger.info(
            "Exported RDF: %s (%d triples, format=%s)",
            out_path,
            len(triples),
            format,
        )
        return out_path

    def export_simulation_as_rdf(
        self,
        scenario_id: str,
        total_rainfall_mm: float,
        total_runoff_mm: float,
        total_recharge_m3: float,
        total_storage_m3: float,
        water_available_mm: float,
        filename: str | None = None,
    ) -> Path:
        """Export simulation results as RDF triples using the project
        ontology namespace (dh:).

        Parameters
        ----------
        scenario_id : str
            Scenario identifier.
        total_rainfall_mm : float
            Total rainfall [mm].
        total_runoff_mm : float
            Total runoff [mm].
        total_recharge_m3 : float
            Total groundwater recharge [m³].
        total_storage_m3 : float
            Total storage [m³].
        water_available_mm : float
            Water available [mm].
        filename : str, optional
            Output filename.

        Returns
        -------
        Path
            Path to the exported RDF file.
        """
        if filename is None:
            filename = f"{scenario_id}_simulation.ttl"

        result_uri = URIRef(f"{DH}Result_{scenario_id}")

        g = Graph()
        g.bind("dh", DH)
        g.bind("sosa", SOSA)
        g.bind("ssn", SSN)

        # Result is a WaterAvailability
        g.add((result_uri, RDF.type, DH.WaterAvailability))
        g.add((result_uri, DH.scenarioId, Literal(scenario_id)))
        g.add(
            (result_uri, DH.totalRainfallMM, Literal(total_rainfall_mm))
        )
        g.add(
            (result_uri, DH.totalRunoffMM, Literal(total_runoff_mm))
        )
        g.add(
            (
                result_uri,
                DH.totalGroundwaterRechargeM3,
                Literal(total_recharge_m3),
            )
        )
        g.add(
            (result_uri, DH.totalStorageM3, Literal(total_storage_m3))
        )
        g.add(
            (result_uri, DH.waterAvailableMM, Literal(water_available_mm))
        )
        g.add((result_uri, DH.isSimulated, Literal(True)))

        out_path = self.output_dir / self._ensure_extension(filename, ".ttl")
        g.serialize(destination=str(out_path), format="turtle")

        self.logger.info(
            "Exported simulation RDF: %s (%d triples)",
            out_path,
            len(g),
        )
        return out_path

    # ------------------------------------------------------------------
    # PDF report export (placeholder - reports generated via matplotlib)
    # ------------------------------------------------------------------

    def export_report_pdf(
        self,
        report_content: str,
        filename: str,
    ) -> Path:
        """Export a report as a PDF file.

        Parameters
        ----------
        report_content : str
            Report content (HTML or text).
        filename : str
            Output filename (.pdf extension added if missing).

        Returns
        -------
        Path
            Path to the exported PDF file.
        """
        out_path = self.output_dir / self._ensure_extension(filename, ".pdf")

        # Simple text-based PDF using reportlab if available, otherwise
        # save as text with .pdf extension for manual processing
        try:
            from reportlab.lib.pagesizes import letter
            from reportlab.pdfgen import canvas

            c = canvas.Canvas(str(out_path), pagesize=letter)
            c.setFont("Helvetica", 12)
            c.drawString(72, 750, "Dryland Water Harvesting - Simulation Report")
            c.setFont("Helvetica", 10)
            c.drawString(72, 735, "Provenance: synthetic_test_fixture")
            c.drawString(72, 720, "Is simulated: True")

            y = 700
            for line in report_content.split("\n")[:50]:
                c.drawString(72, y, line[:95])
                y -= 14

            c.save()
        except ImportError:
            # Fallback: save as text with .pdf extension
            out_path.write_text(report_content, encoding="utf-8")
            self.logger.warning(
                "reportlab not installed; saved report as text with .pdf extension: %s",
                out_path,
            )

        self.logger.info("Exported PDF report: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_extension(filename: str, ext: str) -> str:
        """Ensure the filename has the correct extension."""
        if not filename.lower().endswith(ext.lower()):
            filename = filename + ext
        return filename

    def list_exports(self) -> list[str]:
        """List all exported files in the output directory."""
        return sorted(p.name for p in self.output_dir.iterdir() if p.is_file())


# ---------------------------------------------------------------------------
# Convenience functions
# ---------------------------------------------------------------------------


def export_to_csv(
    data: list[dict[str, Any]],
    filename: str,
    output_dir: str | Path | None = None,
) -> Path:
    """Export tabular data to CSV.

    Parameters
    ----------
    data : list of dict
        Tabular data to export.
    filename : str
        Output filename.
    output_dir : str or Path, optional
        Output directory.

    Returns
    -------
    Path
        Path to the exported CSV file.
    """
    exporter = DataExporter(output_dir=output_dir)
    return exporter.export_csv(data, filename)


def export_to_geojson(
    features: list[dict[str, Any]],
    filename: str,
    output_dir: str | Path | None = None,
    crs: str = "EPSG:4326",
) -> Path:
    """Export vector data as GeoJSON.

    Parameters
    ----------
    features : list of dict
        GeoJSON feature dictionaries.
    filename : str
        Output filename.
    output_dir : str or Path, optional
        Output directory.
    crs : str
        Coordinate reference system.

    Returns
    -------
    Path
        Path to the exported GeoJSON file.
    """
    exporter = DataExporter(output_dir=output_dir)
    return exporter.export_geojson(features, filename, crs=crs)


def export_to_geotiff(
    data: np.ndarray,
    transform: Any,
    crs: str,
    filename: str,
    output_dir: str | Path | None = None,
    **kwargs: Any,
) -> Path:
    """Export a numpy array as a georeferenced GeoTIFF.

    Parameters
    ----------
    data : np.ndarray
        2D numpy array of raster values.
    transform : rasterio.Affine or list of 6
        Affine transform.
    crs : str
        Coordinate reference system.
    filename : str
        Output filename.
    output_dir : str or Path, optional
        Output directory.
    **kwargs : dict
        Additional arguments passed to export_geotiff (nodata, units, etc.).

    Returns
    -------
    Path
        Path to the exported GeoTIFF file.
    """
    exporter = DataExporter(output_dir=output_dir)
    return exporter.export_geotiff(
        data=data,
        transform=transform,
        crs=crs,
        filename=filename,
        **kwargs,
    )


def export_to_rdf(
    triples: list[tuple[str, str, str]],
    filename: str,
    output_dir: str | Path | None = None,
    format: str = "turtle",
) -> Path:
    """Export RDF triples to a file.

    Parameters
    ----------
    triples : list of tuple
        List of (subject, predicate, object) triples.
    filename : str
        Output filename.
    output_dir : str or Path, optional
        Output directory.
    format : str
        Serialization format.

    Returns
    -------
    Path
        Path to the exported RDF file.
    """
    exporter = DataExporter(output_dir=output_dir)
    return exporter.export_rdf(triples, filename, format=format)

