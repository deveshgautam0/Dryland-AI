"""Common preprocessing pipeline for multi-source geospatial and time-series data.

Provides a unified preprocessing framework that integrates datasets from all
seven original data sources (IMD, NASA POWER, NBSS&LUP, Bhuvan NRSC, SRTM DEM,
CGWB, India Water Portal) into a consistent pipeline.

Key distinctions:
- RAW: Unchanged source data downloaded from providers
- CLEANED: Data with missing values identified, duplicates removed, units validated
- DERIVED: Data produced by processing (slope from DEM, aggregates, etc.)
- SYNTHETIC: Test fixtures — clearly labeled, NOT research observations

No synthetic data is ever presented as real observations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr

from src.utils.logging_config import get_logger
from src.utils.metadata import DatasetMetadata, DatasetMetadataRegistry, utc_now_iso
from src.utils.path_manager import PROCESSED_DIR, RAW_DIR, ensure_directory


class CommonPipelineError(Exception):
    """Base exception for common pipeline errors."""


class DataCategory:
    """Data category constants for distinguishing data provenance."""

    RAW = "raw"
    CLEANED = "cleaned"
    DERIVED = "derived"
    SYNTHETIC = "synthetic"


class CommonPipeline:
    """Common preprocessing pipeline for multi-source data integration.

    Parameters
    ----------
    target_crs : str, optional
        Target CRS for all outputs. Defaults to EPSG:4326.
    output_dir : str or Path, optional
        Directory for processed outputs. Defaults to data/processed/common/.
    """

    def __init__(
        self,
        target_crs: str = "EPSG:4326",
        output_dir: Optional[str | Path] = None,
    ) -> None:
        self.logger = get_logger(__name__)

        # Validate target CRS
        try:
            from pyproj import CRS

            CRS.from_user_input(target_crs)
        except Exception as exc:
            raise ValueError(
                f"Invalid target CRS: {target_crs}. Error: {exc}"
            ) from exc

        self.target_crs = target_crs

        if output_dir is None:
            self.output_dir = PROCESSED_DIR / "common"
        else:
            self.output_dir = Path(output_dir)

        ensure_directory(self.output_dir)
        self._registry = DatasetMetadataRegistry(self.output_dir)

        self.logger.info(
            "CommonPipeline initialized: output_dir=%s, target_crs=%s",
            self.output_dir,
            self.target_crs,
        )

    # ------------------------------------------------------------------
    # CRS validation and transformation
    # ------------------------------------------------------------------

    def validate_crs(
        self,
        gdf: gpd.GeoDataFrame,
    ) -> dict:
        """Validate that a GeoDataFrame's CRS matches the target CRS.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Spatial data to validate.

        Returns
        -------
        dict
            CRS validation results.
        """
        if gdf.crs is None:
            raise ValueError(
                "GeoDataFrame has no CRS set. Assign a CRS before calling validate_crs()."
            )

        source_crs_str = str(gdf.crs)

        result = {
            "source_crs": source_crs_str,
            "target_crs": self.target_crs,
            "matches": source_crs_str == self.target_crs,
            "reprojection_needed": source_crs_str != self.target_crs,
        }

        if not result["matches"]:
            self.logger.warning(
                "CRS mismatch: source=%s, target=%s",
                source_crs_str,
                self.target_crs,
            )
        else:
            self.logger.info("CRS consistent: %s", self.target_crs)

        return result

    def reproject_gdf(
        self,
        gdf: gpd.GeoDataFrame,
    ) -> gpd.GeoDataFrame:
        """Reproject a GeoDataFrame to the target CRS.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Spatial data to reproject.

        Returns
        -------
        gpd.GeoDataFrame
            Reprojected GeoDataFrame.
        """
        if gdf.crs is None:
            raise ValueError(
                "GeoDataFrame has no CRS set. Assign a CRS before calling reproject_gdf()."
            )

        if str(gdf.crs) != self.target_crs:
            self.logger.info(
                "Reprojecting from %s to %s", gdf.crs, self.target_crs
            )
            gdf = gdf.to_crs(self.target_crs)

        return gdf

    def validate_xarray_crs(
        self,
        ds: xr.Dataset,
    ) -> dict:
        """Validate CRS metadata in an xarray Dataset.

        Parameters
        ----------
        ds : xr.Dataset
            Dataset to validate.

        Returns
        -------
        dict
            CRS validation results.
        """
        source_crs = ds.attrs.get("crs", "not specified")

        result = {
            "source_crs": source_crs,
            "target_crs": self.target_crs,
            "matches": source_crs == self.target_crs,
            "reprojection_needed": source_crs != self.target_crs,
        }

        return result

    # ------------------------------------------------------------------
    # Spatial alignment
    # ------------------------------------------------------------------

    def align_rasters(
        self,
        datasets: list[xr.Dataset],
        reference: xr.Dataset,
        method: str = "nearest",
    ) -> list[xr.Dataset]:
        """Align multiple raster datasets to a common spatial grid.

        Uses nearest-neighbor resampling for categorical data and bilinear
        for continuous data. The method parameter controls this.

        Parameters
        ----------
        datasets : list of xr.Dataset
            Datasets to align.
        reference : xr.Dataset
            Reference dataset with target spatial grid.
        method : str
            Resampling method: 'nearest' for categorical, 'bilinear' for
            continuous.

        Returns
        -------
        list of xr.Dataset
            Aligned datasets.
        """
        aligned = []

        # Extract reference coordinates
        ref_lat = (
            reference["lat"].values
            if "lat" in reference.coords
            else reference["y"].values
        )
        ref_lon = (
            reference["lon"].values
            if "lon" in reference.coords
            else reference["x"].values
        )

        target_coords = {}
        if "lat" in reference.coords and "lon" in reference.coords:
            target_coords = {"lat": ref_lat, "lon": ref_lon}
        elif "y" in reference.coords and "x" in reference.coords:
            target_coords = {"y": ref_lat, "x": ref_lon}

        for i, ds in enumerate(datasets):
            try:
                aligned_ds = ds.interp(target_coords, method=method)
                aligned_ds.attrs = ds.attrs.copy()
                aligned_ds.attrs["spatially_aligned"] = True
                aligned_ds.attrs["alignment_method"] = method
                aligned_ds.attrs["alignment_reference"] = "common_grid"
                aligned.append(aligned_ds)
                self.logger.info(
                    "Aligned dataset %d to reference grid", i
                )
            except Exception as exc:  # noqa: BLE001
                self.logger.error(
                    "Failed to align dataset %d: %s", i, exc
                )
                raise CommonPipelineError(
                    f"Spatial alignment failed for dataset {i}: {exc}"
                ) from exc

        return aligned

    def align_vectors_to_bbox(
        self,
        gdf: gpd.GeoDataFrame,
        minx: float,
        miny: float,
        maxx: float,
        maxy: float,
    ) -> gpd.GeoDataFrame:
        """Clip vector data to a common bounding box.

        Parameters
        ----------
        gdf : gpd.GeoDataFrame
            Vector data to clip.
        minx, miny, maxx, maxy : float
            Bounding box in the GeoDataFrame's CRS.

        Returns
        -------
        gpd.GeoDataFrame
            Clipped vector data.
        """
        from shapely.geometry import box

        clip_box = box(minx, miny, maxx, maxy)
        clipped = gdf[gdf.intersects(clip_box)].copy()
        clipped = clipped.clip(clip_box)

        self.logger.info(
            "Clipped vector data: %d -> %d features",
            len(gdf),
            len(clipped),
        )
        return clipped

    # ------------------------------------------------------------------
    # Temporal alignment
    # ------------------------------------------------------------------

    def align_time_series(
        self,
        dfs: list[pd.DataFrame],
        date_column: str = "date",
        freq: str = "D",
        method: str = "inner",
    ) -> list[pd.DataFrame]:
        """Align multiple time-series DataFrames to a common time axis.

        Parameters
        ----------
        dfs : list of pd.DataFrame
            Time-series DataFrames to align.
        date_column : str
            Name of the date column.
        freq : str
            Target frequency ('D' for daily, 'M' for monthly, 'A' for annual).
        method : str
            Join method: 'inner' (common dates only), 'outer' (all dates).

        Returns
        -------
        list of pd.DataFrame
            Aligned DataFrames.
        """
        # Validate that every DataFrame has the requested date column so that
        # a missing column is reported clearly (naming the column) rather than
        # being swallowed into a vague "no valid dates found" error below.
        for i, df in enumerate(dfs):
            if date_column not in df.columns:
                raise ValueError(
                    f"DataFrame {i} missing required date column '{date_column}'"
                )

        # Build common time axis
        all_dates = []
        for df in dfs:
            if date_column in df.columns:
                dates = pd.to_datetime(df[date_column], errors="coerce")
                all_dates.extend(dates.dropna().tolist())

        if not all_dates:
            raise CommonPipelineError(
                "No valid dates found in any DataFrame for temporal alignment"
            )

        all_dates = pd.DatetimeIndex(all_dates)
        common_start = all_dates.min()
        common_end = all_dates.max()

        if freq == "D":
            common_axis = pd.date_range(common_start, common_end, freq="D")
        elif freq == "M":
            common_axis = pd.date_range(common_start, common_end, freq="ME")
        elif freq == "A":
            common_axis = pd.date_range(common_start, common_end, freq="YE")
        else:
            raise CommonPipelineError(
                f"Unsupported frequency: {freq}"
            )

        aligned = []
        for i, df in enumerate(dfs):
            if date_column not in df.columns:
                raise ValueError(
                    f"DataFrame {i} missing required date column '{date_column}'"
                )
            df_copy = df.copy()
            df_copy[date_column] = pd.to_datetime(
                df_copy[date_column], errors="coerce"
            )

            if method == "inner":
                # Keep only dates in the common axis
                df_copy = df_copy[
                    df_copy[date_column].isin(common_axis)
                ]
            elif method == "outer":
                # Reindex to full common axis
                df_copy = df_copy.set_index(date_column)
                df_copy = df_copy.reindex(common_axis)
                df_copy = df_copy.reset_index().rename(
                    columns={"index": date_column}
                )

            df_copy.attrs = df.attrs.copy()
            df_copy.attrs["temporally_aligned"] = True
            df_copy.attrs["alignment_freq"] = freq
            df_copy.attrs["alignment_method"] = method

            aligned.append(df_copy)
            self.logger.info(
                "Aligned time series %d: %d -> %d records",
                i,
                len(df),
                len(df_copy),
            )

        return aligned

    # ------------------------------------------------------------------
    # Missing-data reporting
    # ------------------------------------------------------------------

    def report_missing(
        self,
        df: pd.DataFrame,
        columns: Optional[list[str]] = None,
    ) -> dict:
        """Report missing values in a DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to check.
        columns : list of str, optional
            Specific columns to check. If None, checks all columns.

        Returns
        -------
        dict
            Missing value report.
        """
        if columns is None:
            columns = [c for c in df.columns if c != "geometry"]

        report = {
            "total_rows": len(df),
            "columns_checked": len(columns),
            "column_reports": {},
            "overall_missing_percentage": 0.0,
        }

        total_missing = 0
        total_values = 0

        for col in columns:
            if col not in df.columns:
                continue
            total = len(df[col])
            missing = int(df[col].isna().sum())
            total_missing += missing
            total_values += total

            report["column_reports"][col] = {
                "total_values": total,
                "missing_values": missing,
                "missing_percentage": float(
                    missing / total * 100 if total > 0 else 0.0
                ),
            }

        report["overall_missing_percentage"] = float(
            total_missing / total_values * 100 if total_values > 0 else 0.0
        )

        self.logger.info(
            "Missing data report: %.2f%% overall missing",
            report["overall_missing_percentage"],
        )
        return report

    # ------------------------------------------------------------------
    # Duplicate detection
    # ------------------------------------------------------------------

    def detect_duplicates(
        self,
        df: pd.DataFrame,
        subset: Optional[list[str]] = None,
    ) -> dict:
        """Detect duplicate rows in a DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to check.
        subset : list of str, optional
            Columns to consider for duplicate detection.

        Returns
        -------
        dict
            Duplicate detection results.
        """
        duplicates = df.duplicated(subset=subset, keep=False)
        n_duplicates = int(duplicates.sum())

        result = {
            "total_rows": len(df),
            "duplicate_rows": n_duplicates,
            "duplicate_percentage": float(
                n_duplicates / len(df) * 100 if len(df) > 0 else 0.0
            ),
            "has_duplicates": n_duplicates > 0,
        }

        if n_duplicates > 0:
            result["duplicate_indices"] = df.index[duplicates].tolist()[:100]

        self.logger.info(
            "Duplicate detection: %d duplicate rows (%.2f%%)",
            n_duplicates,
            result["duplicate_percentage"],
        )
        return result

    def remove_duplicates(
        self,
        df: pd.DataFrame,
        subset: Optional[list[str]] = None,
        keep: str = "first",
    ) -> pd.DataFrame:
        """Remove duplicate rows from a DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to deduplicate.
        subset : list of str, optional
            Columns to consider for duplicate detection.
        keep : str
            Which duplicate to keep ('first', 'last', False).

        Returns
        -------
        pd.DataFrame
            Deduplicated DataFrame.
        """
        before = len(df)
        df_clean = df.drop_duplicates(subset=subset, keep=keep)
        after = len(df_clean)

        self.logger.info(
            "Removed %d duplicate rows (%d -> %d)",
            before - after,
            before,
            after,
        )
        return df_clean

    # ------------------------------------------------------------------
    # Unit consistency checks
    # ------------------------------------------------------------------

    def check_units(
        self,
        df: pd.DataFrame,
        expected_units: dict[str, str],
    ) -> dict:
        """Check that DataFrame columns have expected units.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame with unit attributes.
        expected_units : dict of str to str
            Mapping of column name to expected unit.

        Returns
        -------
        dict
            Unit consistency check results.
        """
        results = {}
        all_consistent = True

        for col, expected in expected_units.items():
            if col not in df.columns:
                results[col] = {
                    "present": False,
                    "consistent": False,
                    "error": "Column not found",
                }
                all_consistent = False
                continue

            # Try Series.attrs first, then check for a "unit"/"units" data column
            actual = None
            if hasattr(df[col], "attrs"):
                actual = df[col].attrs.get("units")
            if actual is None:
                actual = df.attrs.get(f"{col}_units")
            if actual is None:
                for unit_col in ("unit", "units"):
                    if unit_col in df.columns:
                        vals = df[unit_col].dropna().unique()
                        if len(vals) > 0:
                            actual = str(vals[0])
                            break

            if actual is None:
                actual = "not specified"

            consistent = actual == expected

            results[col] = {
                "present": True,
                "expected": expected,
                "actual": actual,
                "consistent": consistent,
            }

            if not consistent:
                all_consistent = False
                self.logger.warning(
                    "Unit mismatch for %s: expected %s, got %s",
                    col,
                    expected,
                    actual,
                )

        results["all_consistent"] = all_consistent
        return results

    # ------------------------------------------------------------------
    # Quality report
    # ------------------------------------------------------------------

    def generate_quality_report(
        self,
        df: pd.DataFrame,
        name: str = "dataset",
    ) -> dict:
        """Generate a comprehensive quality report for a DataFrame.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to assess.
        name : str
            Dataset name for the report.

        Returns
        -------
        dict
            Quality report.
        """
        report = {
            "dataset_name": name,
            "assessment_date": utc_now_iso(),
            "total_rows": len(df),
            "total_columns": len(df.columns),
        }

        # Missing data
        report["missing_data"] = self.report_missing(df)

        # Duplicates
        report["duplicates"] = self.detect_duplicates(df)

        # Column-level stats
        column_stats = {}
        for col in df.columns:
            if col == "geometry":
                continue
            col_info = {
                "dtype": str(df[col].dtype),
                "null_count": int(df[col].isna().sum()),
                "null_percentage": float(
                    df[col].isna().sum() / len(df) * 100
                ),
            }
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info.update(
                    {
                        "min": float(df[col].min()),
                        "max": float(df[col].max()),
                        "mean": float(df[col].mean()),
                    }
                )
            column_stats[col] = col_info
        report["column_stats"] = column_stats

        # Overall quality score (0-100)
        missing_pct = report["missing_data"]["overall_missing_percentage"]
        dup_pct = report["duplicates"]["duplicate_percentage"]
        quality_score = max(0, 100 - missing_pct - dup_pct)
        report["quality_score"] = round(quality_score, 2)

        self.logger.info(
            "Quality report for %s: score=%.1f/100",
            name,
            quality_score,
        )
        return report

    # ------------------------------------------------------------------
    # Metadata preservation
    # ------------------------------------------------------------------

    def create_metadata(
        self,
        file_path: str | Path,
        source: str = "common_pipeline",
        dataset_name: str = "processed_dataset",
        data_category: str = DataCategory.CLEANED,
        time_coverage_start: Optional[str] = None,
        time_coverage_end: Optional[str] = None,
        spatial_resolution: Optional[str] = None,
        temporal_resolution: Optional[str] = None,
        units: Optional[str] = None,
        crs: str = "EPSG:4326",
        file_format: str = "CSV",
        geographic_coverage: str = "India",
        access_method: str = "common_preprocessing_pipeline",
        api_endpoint: Optional[str] = None,
        licensing: Optional[str] = None,
        missing_value_info: Optional[dict] = None,
        processing_history: Optional[list] = None,
        notes: Optional[str] = None,
    ) -> DatasetMetadata:
        """Create a DatasetMetadata record for a processed dataset.

        Parameters
        ----------
        file_path : str or Path
            Path to the dataset file.
        source : str
            Original data source.
        dataset_name : str
            Name of the dataset.
        data_category : str
            Data category: 'raw', 'cleaned', 'derived', or 'synthetic'.
        time_coverage_start : str, optional
            Start of time coverage (ISO-8601).
        time_coverage_end : str, optional
            End of time coverage (ISO-8601).
        spatial_resolution : str, optional
            Spatial resolution.
        temporal_resolution : str, optional
            Temporal resolution.
        units : str, optional
            Physical units.
        crs : str
            Coordinate reference system.
        file_format : str
            File format.
        geographic_coverage : str
            Geographic coverage.
        access_method : str
            How the data was accessed.
        api_endpoint : str, optional
            API endpoint.
        licensing : str, optional
            Licensing information.
        missing_value_info : dict, optional
            Missing value statistics.
        processing_history : list, optional
            Processing history entries.
        notes : str, optional
            Additional notes.

        Returns
        -------
        DatasetMetadata
            The created metadata record.
        """
        # Validate data category
        valid_categories = [
            DataCategory.RAW,
            DataCategory.CLEANED,
            DataCategory.DERIVED,
            DataCategory.SYNTHETIC,
        ]
        if data_category not in valid_categories:
            raise CommonPipelineError(
                f"Invalid data_category: {data_category}. "
                f"Must be one of {valid_categories}"
            )

        meta = DatasetMetadata(
            source=source,
            download_date=utc_now_iso(),
            format=file_format,
            units=units or "not specified",
            crs=crs,
            resolution=spatial_resolution or "not specified",
            geographic_coverage=geographic_coverage,
            temporal_resolution=temporal_resolution or "not specified",
            access_method=access_method,
            licensing=licensing,
            file_path=str(file_path),
            spatial_resolution=spatial_resolution or "not specified",
            notes=(
                f"Dataset: {dataset_name}; "
                f"Data category: {data_category}; "
                f"Time coverage: {time_coverage_start} to {time_coverage_end}; "
                f"Missing value info: {missing_value_info}; "
                f"Processing history: {processing_history}; "
                f"Notes: {notes or ''}"
            ),
            raw_file=data_category == DataCategory.RAW,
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

    # ------------------------------------------------------------------
    # Categorize data
    # ------------------------------------------------------------------

    @staticmethod
    def is_synthetic(df: pd.DataFrame) -> bool:
        """Check if a DataFrame is marked as synthetic test data.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to check.

        Returns
        -------
        bool
            True if marked as synthetic.
        """
        return df.attrs.get("data_category") == DataCategory.SYNTHETIC

    @staticmethod
    def mark_synthetic(
        df: pd.DataFrame,
        notes: str = "Synthetic test fixture",
    ) -> pd.DataFrame:
        """Mark a DataFrame as synthetic test data.

        Parameters
        ----------
        df : pd.DataFrame
            DataFrame to mark.
        notes : str
            Explanatory notes.

        Returns
        -------
        pd.DataFrame
            Marked DataFrame.
        """
        df = df.copy()
        df.attrs["data_category"] = DataCategory.SYNTHETIC
        df.attrs["synthetic_notes"] = f"{notes} — NOT research observations"
        df.attrs["source"] = "synthetic_test_fixture"
        return df
