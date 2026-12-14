#!/usr/bin/env python3
"""
Map export functionality for the Dryland Water Harvesting project.

Exports geospatial map figures and raster layers to reusable formats:
PNG, PDF, and GeoTIFF. All exports preserve provenance metadata and
clearly mark synthetic test data.

CRITICAL DESIGN PRINCIPLES:
1. No genuine data is available — all exports use synthetic test fixtures.
2. Missing values are preserved as NoData (never mapped as zero).
3. CRS, units, and provenance are embedded in export metadata.
4. All exports carry an explicit "synthetic test fixture" label.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import logging

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.transform import from_bounds
from rasterio.crs import CRS

from src.utils.logging_config import get_logger


# ---------------------------------------------------------------------------
# Map exporter class
# ---------------------------------------------------------------------------


class MapExporter:
    """Exports geospatial maps and raster layers to reusable formats.

    Supports:
    - PNG: raster image of rendered map figures
    - PDF: vector/raster PDF of rendered map figures
    - GeoTIFF: georeferenced raster export with CRS and NoData

    All exports embed provenance metadata and clearly mark synthetic
    test data.
    """

    def __init__(
        self,
        output_dir: str | Path | None = None,
    ) -> None:
        self.logger = get_logger(__name__)

        if output_dir is None:
            from src.utils.path_manager import OUTPUTS_DIR
            self.output_dir = OUTPUTS_DIR / "visualization" / "exports"
        else:
            self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.logger.info("MapExporter initialized: output_dir=%s", self.output_dir)

    # ------------------------------------------------------------------
    # Figure export (PNG / PDF)
    # ------------------------------------------------------------------

    def export_figure(
        self,
        fig: Any,
        filename: str,
        fmt: str = "png",
        dpi: int = 150,
        metadata: dict[str, Any] | None = None,
    ) -> Path:
        """Export a matplotlib figure to PNG or PDF.

        Parameters
        ----------
        fig : matplotlib.figure.Figure
            The figure to export.
        filename : str
            Output filename (extension is added automatically if missing).
        fmt : str
            Export format: "png" or "pdf".
        dpi : int
            Output resolution (PNG only; PDF is vector).
        metadata : dict, optional
            Additional metadata to embed (provenance, units, source).

        Returns
        -------
        Path
            Path to the exported file.
        """
        if fmt not in ("png", "pdf"):
            raise ValueError(f"Unsupported format: {fmt}. Use 'png' or 'pdf'.")

    def export_figure(
        self,
        fig: Any,
        filename: str,
        fmt: str = "png",
        dpi: int = 150,
        metadata: dict[str, Any] | None = None,
    ) -> Path:
        """Export a matplotlib figure to PNG or PDF.

        Parameters
        ----------
        fig : matplotlib.figure.Figure
            The figure to export.
        filename : str
            Output filename (extension is added automatically if missing).
        fmt : str
            Export format: "png" or "pdf".
        dpi : int
            Output resolution (PNG only; PDF is vector).
        metadata : dict, optional
            Additional metadata to embed (provenance, units, source).

        Returns
        -------
        Path
            Path to the exported file.
        """
        if fmt not in ("png", "pdf"):
            raise ValueError(f"Unsupported format: {fmt}. Use 'png' or 'pdf'.")

        out_path = self.output_dir / self._ensure_extension(filename, fmt)

        # Build metadata dict with provenance warning (saved as sidecar JSON
        # via export_layer_metadata; matplotlib savefig supports only limited
        # metadata keys depending on backend)
        export_metadata = {
            "provenance": "synthetic_test_fixture",
            "is_simulated": True,
            "not_field_validated": True,
            "export_timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if metadata:
            export_metadata.update(metadata)

        # Save the figure with a minimal Description containing provenance
        description = (
            f"{export_metadata.get('provenance', 'unknown')} | "
            f"{export_metadata.get('export_timestamp', '')} | "
            f"NOT field-validated"
        )

        if fmt == "png":
            fig.savefig(
                out_path,
                dpi=dpi,
                bbox_inches="tight",
                metadata={"Description": description},
            )
        else:  # pdf
            fig.savefig(
                out_path,
                format="pdf",
                bbox_inches="tight",
                metadata={
                    "Title": "Dryland Water Harvesting Map",
                    "Description": description,
                    "Creator": "Dryland Water Harvesting Project",
                },
            )

        self.logger.info("Exported figure: %s (format=%s)", out_path, fmt)
        return out_path

    def export_figure_from_path(
        self,
        image_path: str | Path,
        output_filename: str | None = None,
        fmt: str = "png",
        dpi: int = 150,
    ) -> Path:
        """Re-export an existing image file to a different format.

        Parameters
        ----------
        image_path : str or Path
            Path to the source image file.
        output_filename : str, optional
            Output filename. Defaults to source stem with new extension.
        fmt : str
            Output format: "png" or "pdf".
        dpi : int
            Output resolution.

        Returns
        -------
        Path
            Path to the exported file.
        """
        source = Path(image_path)
        if not source.exists():
            raise FileNotFoundError(f"Source image not found: {source}")

        if output_filename is None:
            output_filename = source.stem + f".{fmt}"

        fig = plt.figure()
        img = plt.imread(source)
        plt.imshow(img)
        plt.axis("off")

        return self.export_figure(fig, output_filename, fmt=fmt, dpi=dpi)

    # ------------------------------------------------------------------
    # Raster export (GeoTIFF)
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

        Missing values are written as NoData (never mapped as zero).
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
            Data provenance label (default: "synthetic_test_fixture").
        dtype : str
            Output data type (default: "float32").

        Returns
        -------
        Path
            Path to the exported GeoTIFF.
        """
        out_path = self.output_dir / self._ensure_extension(filename, "tif")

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
        crs_obj = CRS.from_string(crs)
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

    def export_raster_layer(
        self,
        layer_data: np.ndarray,
        layer_crs: str,
        layer_transform: Any,
        layer_name: str,
        units: str | None = None,
        nodata: float | None = None,
        provenance: str = "synthetic_test_fixture",
    ) -> Path:
        """Export a single raster layer as GeoTIFF with layer metadata.

        Convenience wrapper around export_geotiff with layer-specific
        naming and metadata.

        Parameters
        ----------
        layer_data : np.ndarray
            2D raster values.
        layer_crs : str
            Coordinate reference system.
        layer_transform : rasterio.Affine or list
            Affine transform.
        layer_name : str
            Layer name (used in filename and tags).
        units : str, optional
            Physical units.
        nodata : float, optional
            NoData value.
        provenance : str
            Data provenance label.

        Returns
        -------
        Path
            Path to the exported GeoTIFF.
        """
        safe_name = "".join(
            c if c.isalnum() or c in ("-", "_") else "_"
            for c in layer_name
        )
        filename = f"{safe_name}.tif"

        return self.export_geotiff(
            data=layer_data,
            transform=layer_transform,
            crs=layer_crs,
            filename=filename,
            nodata=nodata,
            units=units,
            provenance=provenance,
        )

    # ------------------------------------------------------------------
    # Metadata export
    # ------------------------------------------------------------------

    def export_layer_metadata(
        self,
        layers: list[dict[str, Any]],
        filename: str | None = None,
    ) -> Path:
        """Export layer metadata as a JSON sidecar file.

        Records provenance, units, CRS, and other metadata for all
        layers in a map, enabling traceability and reproducibility.

        Parameters
        ----------
        layers : list of dict
            Layer metadata dictionaries.
        filename : str, optional
            Output filename. Defaults to a timestamped name.

        Returns
        -------
        Path
            Path to the exported JSON file.
        """
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"layer_metadata_{timestamp}.json"

        out_path = self.output_dir / filename

        metadata = {
            "provenance": "synthetic_test_fixture",
            "is_simulated": True,
            "not_field_validated": True,
            "export_timestamp": datetime.now(timezone.utc).isoformat(),
            "layers": layers,
        }

        out_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        self.logger.info("Exported layer metadata: %s", out_path)
        return out_path

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _ensure_extension(filename: str, fmt: str) -> str:
        """Ensure the filename has the correct extension for the format."""
        ext_map = {"png": ".png", "pdf": ".pdf", "tif": ".tif"}
        ext = ext_map.get(fmt, f".{fmt}")
        if not filename.lower().endswith(ext):
            filename = filename + ext
        return filename

    def list_exports(self) -> list[str]:
        """List all exported files in the output directory."""
        return sorted(p.name for p in self.output_dir.iterdir() if p.is_file())
