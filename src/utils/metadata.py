"""Dataset metadata schema for the Dryland Water Harvesting project.

Every dataset (raw, processed, or generated) must have metadata recording
download date, source, units, CRS, and resolution where available. Raw data
must never be modified.

This module defines the metadata schema and helpers for creating, validating,
and serializing dataset metadata records.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, field_validator


class DatasetMetadata(BaseModel):
    """Metadata record for a single dataset file or layer.

    All required fields must be populated. Optional fields may be null
    where the information is not available (e.g., for tabular data without CRS).
    """

    # Required fields
    source: str = Field(..., description="Original data source name (e.g., 'IMD', 'SRTM DEM')")
    download_date: str = Field(
        ..., description="ISO-8601 date when the dataset was acquired"
    )
    format: str = Field(..., description="File format (e.g., 'CSV', 'GeoTIFF', 'Shapefile')")
    units: Optional[str] = Field(
        None, description="Physical units of the data values (e.g., 'mm', 'm', 'degrees')"
    )
    crs: Optional[str] = Field(
        None, description="Coordinate reference system (e.g., 'EPSG:4326', 'WGS84/UTM zone 44N')"
    )
    resolution: Optional[str] = Field(
        None, description="Spatial or temporal resolution (e.g., '30m', 'daily', '0.5deg')"
    )
    geographic_coverage: Optional[str] = Field(
        None, description="Geographic coverage (e.g., 'India', 'Global', 'Selected watershed')"
    )
    temporal_resolution: Optional[str] = Field(
        None, description="Temporal resolution for time-series data"
    )
    access_method: Optional[str] = Field(
        None, description="How the data was accessed (e.g., 'API', 'direct download', 'manual request')"
    )
    licensing: Optional[str] = Field(
        None, description="Licensing and usage restrictions"
    )

    # Optional fields
    file_path: Optional[str] = Field(None, description="Relative path to the dataset file")
    checksum: Optional[str] = Field(None, description="SHA-256 checksum for integrity verification")
    spatial_resolution: Optional[str] = Field(
        None, description="Spatial resolution if different from general resolution field"
    )
    notes: Optional[str] = Field(None, description="Additional notes about the dataset")
    raw_file: Optional[bool] = Field(
        None, description="True if this is a raw (unchanged) dataset"
    )

    @field_validator("download_date")
    def _validate_download_date(cls, v: str) -> str:
        """Ensure download_date is a valid ISO-8601 date."""
        try:
            datetime.fromisoformat(v)
        except ValueError as exc:
            raise ValueError(f"download_date must be ISO-8601 format, got: {v}") from exc
        return v

    @field_validator("crs")
    def _validate_crs(cls, v: Optional[str]) -> Optional[str]:
        """Ensure CRS is non-empty if provided."""
        if v is not None and v.strip() == "":
            return None
        return v

    def to_dict(self) -> Dict[str, Any]:
        """Serialize metadata to a dictionary."""
        return self.model_dump(exclude_none=True)

    def to_json(self) -> str:
        """Serialize metadata to JSON string."""
        return self.model_dump_json(exclude_none=True, indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DatasetMetadata":
        """Create metadata from a dictionary."""
        return cls(**data)

    @classmethod
    def from_json(cls, json_str: str) -> "DatasetMetadata":
        """Create metadata from a JSON string."""
        return cls.model_validate_json(json_str)


class DatasetMetadataRegistry:
    """Manages metadata records for all datasets in the project.

    Ensures each dataset has a corresponding metadata file stored alongside it.
    """

    def __init__(self, base_dir: Path | str) -> None:
        self.base_dir = Path(base_dir)
        self._registry: Dict[str, DatasetMetadata] = {}

    def metadata_path_for(self, dataset_path: Path | str) -> Path:
        """Return the metadata file path for a given dataset file.

        Metadata is stored as <dataset_name>.meta.json alongside the dataset.
        """
        dataset_path = Path(dataset_path)
        return dataset_path.with_suffix(dataset_path.suffix + ".meta.json")

    def save_metadata(self, dataset_path: Path | str, metadata: DatasetMetadata) -> Path:
        """Save metadata for a dataset file.

        Args:
            dataset_path: Path to the dataset file.
            metadata: DatasetMetadata instance to save.

        Returns:
            Path to the written metadata file.
        """
        dataset_path = Path(dataset_path)
        meta_path = self.metadata_path_for(dataset_path)
        meta_path.parent.mkdir(parents=True, exist_ok=True)
        meta_path.write_text(metadata.to_json(), encoding="utf-8")
        self._registry[str(dataset_path)] = metadata
        return meta_path

    def load_metadata(self, dataset_path: Path | str) -> Optional[DatasetMetadata]:
        """Load metadata for a dataset file if it exists."""
        dataset_path = Path(dataset_path)
        meta_path = self.metadata_path_for(dataset_path)
        if not meta_path.exists():
            return None
        data = DatasetMetadata.from_json(meta_path.read_text(encoding="utf-8"))
        self._registry[str(dataset_path)] = data
        return data

    def register(self, dataset_path: Path | str, metadata: DatasetMetadata) -> None:
        """Register metadata in memory without writing to disk."""
        self._registry[str(Path(dataset_path))] = metadata

    def get(self, dataset_path: Path | str) -> Optional[DatasetMetadata]:
        """Get registered metadata for a dataset path."""
        return self._registry.get(str(Path(dataset_path)))

    def list_datasets(self) -> Dict[str, DatasetMetadata]:
        """Return all registered metadata records."""
        return dict(self._registry)


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()
