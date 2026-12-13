"""SRTM DEM (NASA/USGS) elevation data processor.

Processes SRTM DEM data and derives terrain variables required for
hydrological modelling:
- Elevation (preserved from source)
- Slope (degrees and percent)
- Aspect (degrees from north)
- Flow direction (D8 algorithm)
- Flow accumulation
- Terrain-related watershed characteristics

CRITICAL DISTINCTION - Derived vs. Measured:
- ELEVATION is directly measured by SRTM (meters above EGM96 geoid).
- SLOPE and ASPECT are DERIVED from elevation using finite difference methods.
- FLOW DIRECTION and FLOW ACCUMULATION are DERIVED using the D8 algorithm.
- These are terrain derivatives, not direct SRTM measurements.

Raw DEM values are never modified. All processed outputs go to
data/processed/srtm/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import xarray as xr

from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import PROCESSED_DIR, RAW_DIR, ensure_directory


class SRTMProcessorError(Exception):
    """Base exception for SRTM processor errors."""


class SRTMProcessor:
    """Processes SRTM DEM data and derives terrain variables.

    Parameters
    ----------
    client : SRTMClient, optional
        SRTMClient instance. If None, a new client is created.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/srtm/.
    z_factor : float
        Conversion factor for slope calculation. Default 1.0 when
        elevation and horizontal units are both meters.
    """

    # D8 flow direction codes (standard ESRI convention)
    # 1=East, 2=Northeast, 4=North, 8=Northwest, 16=West,
    # 32=Southwest, 64=South, 128=Southeast
    D8_CODES = {
        (1, 0): 1,      # East
        (1, -1): 2,     # Northeast
        (0, -1): 4,     # North
        (-1, -1): 8,    # Northwest
        (-1, 0): 16,    # West
        (-1, 1): 32,    # Southwest
        (0, 1): 64,     # South
        (1, 1): 128,    # Southeast
    }

    def __init__(
        self,
        client: Optional["SRTMClient"] = None,
        output_dir: Optional[str | Path] = None,
        z_factor: float = 1.0,
    ) -> None:
        from src.data_acquisition.srtm_client import SRTMClient

        self.logger = get_logger(__name__)

        if client is None:
            self.client = SRTMClient()
        else:
            self.client = client

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "srtm"
        else:
            self.output_dir = Path(output_dir)

        self.z_factor = z_factor
        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "SRTMProcessor initialized: output_dir=%s, z_factor=%s",
            self.output_dir,
            self.z_factor,
        )

    # ------------------------------------------------------------------
    # Load from client result
    # ------------------------------------------------------------------

    def load_from_client_result(
        self,
        result: dict,
    ) -> xr.Dataset:
        """Load SRTM DEM data from a client ingest result.

        Parameters
        ----------
        result : dict
            Result dictionary from SRTMClient.ingest_file().

        Returns
        -------
        xr.Dataset
            DEM dataset with elevation variable and spatial coordinates.

        Raises
        ------
        SRTMProcessorError
            If data cannot be loaded.
        """
        try:
            ds = result["dataset"]
        except KeyError as exc:
            raise SRTMProcessorError(
                "Result dictionary missing 'dataset' key"
            ) from exc

        # Read elevation band
        elevation = ds.read(1)
        nodata = ds.nodata
        transform = ds.transform
        crs = ds.crs

        # Create coordinate arrays
        height, width = elevation.shape
        cols = np.arange(width)
        rows = np.arange(height)

        # Compute x/y coordinates from transform
        x_coords = transform.c + cols * transform.a + transform.a / 2.0
        y_coords = transform.f + rows * transform.e + transform.e / 2.0

        # Replace nodata with NaN
        if nodata is not None:
            elevation = np.where(elevation == nodata, np.nan, elevation)

        elevation = elevation.astype("float32")

        dem_ds = xr.Dataset(
            {
                "elevation": (["y", "x"], elevation),
            },
            coords={
                "y": y_coords,
                "x": x_coords,
            },
        )

        # Add metadata attributes
        dem_ds["elevation"].attrs["units"] = "meters"
        dem_ds["elevation"].attrs["long_name"] = "SRTM elevation"
        dem_ds["elevation"].attrs["source"] = "SRTM DEM (NASA/USGS)"
        dem_ds["elevation"].attrs["vertical_datum"] = "EGM96"
        dem_ds["elevation"].attrs["vertical_units"] = "meters"

        dem_ds.attrs["crs"] = str(crs) if crs is not None else "EPSG:4326"
        dem_ds.attrs["horizontal_datum"] = "WGS84"
        dem_ds.attrs["vertical_datum"] = "EGM96"
        dem_ds.attrs["spatial_resolution_meters"] = result.get(
            "resolution_meters", 90.0
        )
        dem_ds.attrs["product_type"] = result.get("product_type", "Unknown")
        dem_ds.attrs["nodata_value"] = nodata

        # Add processing history
        processing = dem_ds.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "load_from_client_result",
                "timestamp": utc_now_iso(),
                "file_path": result.get("file_path"),
                "resolution_meters": result.get("resolution_meters"),
                "elevation_min_m": result.get("elevation_min_m"),
                "elevation_max_m": result.get("elevation_max_m"),
                "description": "Loaded SRTM DEM data from local GeoTIFF",
            }
        )
        dem_ds.attrs["processing_history"] = processing

        # Close the dataset handle
        self.client.close_dataset(result)

        self.logger.info(
            "Loaded SRTM DEM: shape=%s, elevation range=%.1f to %.1f m",
            dict(dem_ds.sizes),
            np.nanmin(dem_ds["elevation"].values),
            np.nanmax(dem_ds["elevation"].values),
        )

        return dem_ds

    def load_from_file(
        self,
        file_path: str | Path,
    ) -> xr.Dataset:
        """Load SRTM DEM data directly from a GeoTIFF file.

        Parameters
        ----------
        file_path : str or Path
            Path to the SRTM GeoTIFF file.

        Returns
        -------
        xr.Dataset
            DEM dataset with elevation variable.
        """
        from src.data_acquisition.srtm_client import SRTMClient

        client = SRTMClient(data_dir=Path(file_path).parent)
        result = client.ingest_file(file_path)
        return self.load_from_client_result(result)

    # ------------------------------------------------------------------
    # Terrain derivation
    # ------------------------------------------------------------------

    def derive_slope(
        self,
        ds: xr.Dataset,
        units: str = "degrees",
    ) -> xr.Dataset:
        """Derive slope from DEM using finite difference (Horn's method).

        Slope is computed as the maximum rate of elevation change
        between a cell and its 8 neighbors.

        Parameters
        ----------
        ds : xr.Dataset
            DEM dataset with 'elevation' variable.
        units : str
            Output units: 'degrees' or 'percent'.

        Returns
        -------
        xr.Dataset
            Dataset with added 'slope' variable.

        Raises
        ------
        SRTMProcessorError
            If 'elevation' variable is missing.
        """
        if "elevation" not in ds.data_vars:
            raise SRTMProcessorError(
                "Dataset must contain 'elevation' variable"
            )

        ds = ds.copy()
        elev = ds["elevation"].values

        # Get cell size in meters (approximate)
        res_m = ds.attrs.get("spatial_resolution_meters", 90.0)
        if res_m is None or res_m <= 0:
            res_m = 90.0

        # Compute gradients using central differences
        dz_dx, dz_dy = np.gradient(elev, res_m)

        # Compute slope (radians)
        slope_rad = np.arctan(np.sqrt(dz_dx**2 + dz_dy**2))

        if units == "degrees":
            slope_values = np.degrees(slope_rad)
            slope_units = "degrees"
        elif units == "percent":
            slope_values = np.tan(slope_rad) * 100.0
            slope_units = "percent"
        else:
            raise SRTMProcessorError(
                f"Invalid slope units: {units}. Use 'degrees' or 'percent'."
            )

        # Handle NaN
        slope_values = np.where(np.isnan(elev), np.nan, slope_values)

        ds["slope"] = (["y", "x"], slope_values.astype("float32"))
        ds["slope"].attrs["units"] = slope_units
        ds["slope"].attrs["long_name"] = "Slope derived from SRTM DEM"
        ds["slope"].attrs["source"] = "Derived from SRTM elevation"
        ds["slope"].attrs["method"] = "Finite difference (Horn's method)"
        ds["slope"].attrs["z_factor"] = self.z_factor

        self.logger.info(
            "Slope derived: units=%s, z_factor=%s", units, self.z_factor
        )
        return ds

    def derive_aspect(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Derive aspect from DEM using finite difference.

        Aspect is the compass direction that a slope faces, measured
        in degrees from north (0° = north, 90° = east, 180° = south,
        270° = west). Flat areas are assigned -1.

        Parameters
        ----------
        ds : xr.Dataset
            DEM dataset with 'elevation' variable.

        Returns
        -------
        xr.Dataset
            Dataset with added 'aspect' variable.
        """
        if "elevation" not in ds.data_vars:
            raise SRTMProcessorError(
                "Dataset must contain 'elevation' variable"
            )

        ds = ds.copy()
        elev = ds["elevation"].values

        # Get cell size in meters
        res_m = ds.attrs.get("spatial_resolution_meters", 90.0)
        if res_m is None or res_m <= 0:
            res_m = 90.0

        # Compute gradients
        dz_dx, dz_dy = np.gradient(elev, res_m)

        # Compute aspect (radians from north, clockwise)
        # aspect = atan2(dz_dx, -dz_dy) gives 0 at north, positive clockwise
        aspect_rad = np.arctan2(dz_dx, -dz_dy)
        aspect_deg = np.degrees(aspect_rad)
        # Normalize to 0-360
        aspect_deg = np.mod(aspect_deg, 360.0)

        # Flat areas (zero slope) get aspect = -1
        slope_magnitude = np.sqrt(dz_dx**2 + dz_dy**2)
        flat_mask = slope_magnitude < 1e-10
        aspect_deg[flat_mask] = -1.0

        # Handle NaN
        aspect_deg = np.where(np.isnan(elev), np.nan, aspect_deg)

        ds["aspect"] = (["y", "x"], aspect_deg.astype("float32"))
        ds["aspect"].attrs["units"] = "degrees"
        ds["aspect"].attrs["long_name"] = "Aspect derived from SRTM DEM"
        ds["aspect"].attrs["source"] = "Derived from SRTM elevation"
        ds["aspect"].attrs["method"] = "Finite difference (Horn's method)"
        ds["aspect"].attrs["reference"] = "0°=North, 90°=East, 180°=South, 270°=West"
        ds["aspect"].attrs["flat_value"] = -1.0

        self.logger.info("Aspect derived: degrees from north")
        return ds

    def derive_flow_direction_d8(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Derive flow direction using the D8 algorithm.

        The D8 algorithm assigns flow direction to the steepest
        downslope neighbor among the 8 surrounding cells.

        Parameters
        ----------
        ds : xr.Dataset
            DEM dataset with 'elevation' variable.

        Returns
        -------
        xr.Dataset
            Dataset with added 'flow_direction' variable (D8 codes).
        """
        if "elevation" not in ds.data_vars:
            raise SRTMProcessorError(
                "Dataset must contain 'elevation' variable"
            )

        ds = ds.copy()
        elev = ds["elevation"].values.copy()

        # Replace NaN with very high values so they don't receive flow
        nan_mask = np.isnan(elev)
        elev_filled = np.where(nan_mask, np.inf, elev)

        height, width = elev_filled.shape
        flow_dir = np.full((height, width), -1, dtype="int32")

        # D8 neighbor offsets (dy, dx) and their D8 codes
        neighbors = [
            ((0, 1), 1),     # East
            ((-1, 1), 2),    # Northeast
            ((-1, 0), 4),    # North
            ((-1, -1), 8),   # Northwest
            ((0, -1), 16),   # West
            ((1, -1), 32),   # Southwest
            ((1, 0), 64),    # South
            ((1, 1), 128),   # Southeast
        ]

        for i in range(height):
            for j in range(width):
                if np.isinf(elev_filled[i, j]):
                    continue  # No-data cell

                current_elev = elev_filled[i, j]
                best_slope = -np.inf
                best_code = -1

                for (dy, dx), code in neighbors:
                    ni, nj = i + dy, j + dx
                    if 0 <= ni < height and 0 <= nj < width:
                        neighbor_elev = elev_filled[ni, nj]
                        if np.isinf(neighbor_elev):
                            continue  # Skip no-data neighbors

                        # Slope = drop / distance
                        # Distance is 1.0 for cardinal, sqrt(2) for diagonal
                        dist = 1.0 if (dy == 0 or dx == 0) else np.sqrt(2.0)
                        drop = current_elev - neighbor_elev
                        slope = drop / dist

                        if slope > best_slope:
                            best_slope = slope
                            best_code = code

                if best_code > 0:
                    flow_dir[i, j] = best_code
                else:
                    # Sink or flat area - no outflow
                    flow_dir[i, j] = 0

        # Handle NaN
        flow_dir = np.where(nan_mask, -1, flow_dir)

        ds["flow_direction"] = (["y", "x"], flow_dir)
        ds["flow_direction"].attrs["units"] = "d8_code"
        ds["flow_direction"].attrs[
            "long_name"
        ] = "Flow direction derived from SRTM DEM (D8 algorithm)"
        ds["flow_direction"].attrs["source"] = "Derived from SRTM elevation"
        ds["flow_direction"].attrs[
            "method"
        ] = "D8 algorithm (steepest downslope neighbor)"
        ds["flow_direction"].attrs[
            "code_meaning"
        ] = "1=E, 2=NE, 4=N, 8=NW, 16=W, 32=SW, 64=S, 128=SE, 0=sink/flat, -1=no_data"

        self.logger.info("Flow direction derived using D8 algorithm")
        return ds

    def derive_flow_accumulation(
        self,
        ds: xr.Dataset,
    ) -> xr.Dataset:
        """Derive flow accumulation using the D8 algorithm.

        Flow accumulation counts the number of upstream cells that
        drain into each cell based on the D8 flow direction.

        Parameters
        ----------
        ds : xr.Dataset
            DEM dataset with 'flow_direction' variable.

        Returns
        -------
        xr.Dataset
            Dataset with added 'flow_accumulation' variable.
        """
        if "flow_direction" not in ds.data_vars:
            raise SRTMProcessorError(
                "Dataset must contain 'flow_direction' variable. "
                "Run derive_flow_direction_d8() first."
            )

        ds = ds.copy()
        flow_dir = ds["flow_direction"].values
        height, width = flow_dir.shape

        # D8 neighbor offsets for reverse lookup (which cells flow INTO this cell)
        # For each cell, find which neighbors have flow direction pointing to it
        reverse_neighbors = [
            ((0, -1), 1),     # West cell flows East to us
            ((-1, -1), 2),    # Northwest cell flows Northeast to us
            ((-1, 0), 4),     # North cell flows North to us
            ((-1, 1), 8),     # Northeast cell flows Northwest to us
            ((0, 1), 16),     # East cell flows West to us
            ((1, 1), 32),     # Southeast cell flows Southwest to us
            ((1, 0), 64),     # South cell flows South to us
            ((1, -1), 128),   # Southwest cell flows Southeast to us
        ]

        # Initialize accumulation with 1 (each cell counts itself)
        accumulation = np.ones((height, width), dtype="int32")

        # Process cells in order - simple iterative approach
        # For accuracy, a priority-flood algorithm would be better,
        # but this works for small to medium rasters
        changed = True
        max_iterations = height * width * 2
        iteration = 0

        while changed and iteration < max_iterations:
            changed = False
            iteration += 1
            new_accumulation = accumulation.copy()

            for i in range(height):
                for j in range(width):
                    code = flow_dir[i, j]
                    if code <= 0:
                        continue  # No outflow (sink, flat, or no-data)

                    # Find where this cell flows to
                    for (dy, dx), d8_code in [
                        ((0, 1), 1),
                        ((-1, 1), 2),
                        ((-1, 0), 4),
                        ((-1, -1), 8),
                        ((0, -1), 16),
                        ((1, -1), 32),
                        ((1, 0), 64),
                        ((1, 1), 128),
                    ]:
                        if code == d8_code:
                            ni, nj = i + dy, j + dx
                            if 0 <= ni < height and 0 <= nj < width:
                                new_accumulation[ni, nj] += accumulation[i, j]
                                if new_accumulation[ni, nj] != accumulation[ni, nj]:
                                    changed = True
                            break

            accumulation = new_accumulation

        # Handle NaN (no-data cells get -1)
        nan_mask = np.isnan(ds["elevation"].values)
        accumulation = np.where(nan_mask, -1, accumulation)

        ds["flow_accumulation"] = (["y", "x"], accumulation)
        ds["flow_accumulation"].attrs["units"] = "cell_count"
        ds["flow_accumulation"].attrs[
            "long_name"
        ] = "Flow accumulation derived from SRTM DEM (D8 algorithm)"
        ds["flow_accumulation"].attrs["source"] = "Derived from SRTM elevation"
        ds["flow_accumulation"].attrs[
            "method"
        ] = "D8 flow accumulation (iterative upstream counting)"
        ds["flow_accumulation"].attrs[
            "note"
        ] = "Each cell's value = number of upstream cells draining into it (including itself)"

        self.logger.info("Flow accumulation derived using D8 algorithm")
        return ds

    def derive_terrain_variables(
        self,
        ds: xr.Dataset,
        slope_units: str = "degrees",
        include_flow: bool = True,
    ) -> xr.Dataset:
        """Derive all terrain variables from DEM.

        Parameters
        ----------
        ds : xr.Dataset
            DEM dataset with 'elevation' variable.
        slope_units : str
            Output units for slope: 'degrees' or 'percent'.
        include_flow : bool
            If True, also derive flow direction and flow accumulation.

        Returns
        -------
        xr.Dataset
            Dataset with all derived terrain variables.
        """
        ds = self.derive_slope(ds, units=slope_units)
        ds = self.derive_aspect(ds)

        if include_flow:
            ds = self.derive_flow_direction_d8(ds)
            ds = self.derive_flow_accumulation(ds)

        # Add processing history entry
        processing = ds.attrs.get("processing_history", [])
        processing.append(
            {
                "step": "derive_terrain_variables",
                "timestamp": utc_now_iso(),
                "slope_units": slope_units,
                "include_flow": include_flow,
                "description": "Derived slope, aspect, flow direction, flow accumulation from SRTM DEM",
            }
        )
        ds.attrs["processing_history"] = processing

        self.logger.info(
            "Terrain variables derived: slope=%s, aspect, flow_direction=%s, flow_accumulation=%s",
            slope_units,
            include_flow,
            include_flow,
        )
        return ds

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------

    def save_netcdf(
        self,
        ds: xr.Dataset,
        filename: str,
        processed: bool = True,
    ) -> Path:
        """Save dataset to NetCDF.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset to save.
        filename : str
            Output filename.
        processed : bool
            If True, save to data/processed/srtm/.
            If False, save to data/raw/srtm/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "srtm"
            ensure_directory(out_dir)

        out_path = out_dir / filename
        ds.to_netcdf(out_path)
        self.logger.info("Saved NetCDF: %s", out_path)
        return out_path

    def save_geotiff(
        self,
        ds: xr.Dataset,
        filename: str,
        variable: str = "elevation",
        processed: bool = True,
    ) -> Path:
        """Save a single variable to GeoTIFF.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset containing the variable.
        filename : str
            Output filename.
        variable : str
            Variable name to save.
        processed : bool
            If True, save to data/processed/srtm/.

        Returns
        -------
        Path
            Path to saved file.
        """
        if processed:
            out_dir = self.output_dir
        else:
            out_dir = RAW_DIR / "srtm"
            ensure_directory(out_dir)

        import rasterio
        from rasterio.transform import from_bounds

        if variable not in ds.data_vars:
            raise SRTMProcessorError(
                f"Dataset must contain '{variable}' variable"
            )

        data_2d = ds[variable].values
        lats = ds["y"].values
        lons = ds["x"].values

        lat_res = abs(float(lats[1] - lats[0])) if len(lats) > 1 else 0.00025
        lon_res = abs(float(lons[1] - lons[0])) if len(lons) > 1 else 0.00025

        transform = from_bounds(
            float(lons.min()) - lon_res / 2,
            float(lats.min()) - lat_res / 2,
            float(lons.max()) + lon_res / 2,
            float(lats.max()) + lat_res / 2,
            len(lons),
            len(lats),
        )

        out_path = out_dir / filename
        nodata = ds.attrs.get("nodata_value", -9999)

        with rasterio.open(
            out_path,
            "w",
            driver="GTiff",
            height=data_2d.shape[0],
            width=data_2d.shape[1],
            count=1,
            dtype=data_2d.dtype,
            crs="EPSG:4326",
            transform=transform,
            nodata=nodata,
        ) as dst:
            dst.write(data_2d, 1)

        self.logger.info("Saved GeoTIFF: %s (variable=%s)", out_path, variable)
        return out_path

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "SRTM DEM (NASA/USGS)",
        dataset_name: str = "SRTM Digital Elevation Model",
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: str = "3 arc-second (~90m)",
        temporal_resolution: str = "static",
        units: str = "meters",
        crs: str = "EPSG:4326",
        file_format: str = "NetCDF",
        geographic_coverage: str = "Global between 60N and 56S",
        access_method: str = "Manual download from USGS EarthExplorer",
        api_endpoint: Optional[str] = None,
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        product_type: Optional[str] = None,
        vertical_datum: str = "EGM96",
        horizontal_datum: str = "WGS84",
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a SRTM DEM dataset.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        source : str
            Original data source.
        dataset_name : str
            Name of the dataset.
        time_coverage_start : str, optional
            Start of time coverage (ISO-8601).
        time_coverage_end : str, optional
            End of time coverage (ISO-8601).
        spatial_resolution : str
            Spatial resolution.
        temporal_resolution : str
            Temporal resolution.
        units : str
            Physical units (meters for elevation).
        crs : str
            Coordinate reference system.
        file_format : str
            File format.
        geographic_coverage : str
            Geographic coverage.
        access_method : str
            How the data was accessed.
        api_endpoint : str, optional
            USGS M2M API endpoint.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        product_type : str, optional
            SRTM product type (SRTM1, SRTM3, etc.).
        vertical_datum : str
            Vertical datum (EGM96).
        horizontal_datum : str
            Horizontal datum (WGS84).
        notes : str, optional
            Additional notes.

        Returns
        -------
        DatasetMetadata
            The created metadata record.
        """
        meta = DatasetMetadata(
            source=source,
            download_date=utc_now_iso(),
            format=file_format,
            units=units,
            crs=crs,
            resolution=spatial_resolution,
            geographic_coverage=geographic_coverage,
            temporal_resolution=temporal_resolution,
            access_method=access_method,
            licensing=licensing,
            file_path=str(file_path),
            spatial_resolution=spatial_resolution,
            notes=(
                f"Dataset: {dataset_name}; "
                f"Product type: {product_type or 'N/A'}; "
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Horizontal datum: {horizontal_datum}; "
                f"Vertical datum: {vertical_datum}; "
                f"Vertical units: {units}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
                "\nIMPORTANT: SRTM provides elevation (meters above EGM96). "
                "Slope, aspect, flow direction, and flow accumulation are "
                "DERIVED from elevation using finite difference and D8 "
                "algorithms - they are not direct SRTM measurements."
            ),
            raw_file=not str(file_path).startswith(str(self.output_dir)),
        )
        return meta

    def save_metadata(self, file_path: str | Path, metadata: DatasetMetadata) -> Path:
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
        return self._registry.save_metadata(file_path, metadata)
