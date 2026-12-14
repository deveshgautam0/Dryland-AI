#!/usr/bin/env python3
"""
Data Preparation Module for AI Modelling.

Provides functions to prepare data for AI model training from the
Dryland Water Harvesting knowledge graph. All functions are designed to
work with genuine data only - no synthetic data generation.

Key principles:
1. No synthetic data generation - all data must come from genuine sources
2. Data leakage prevention - train/validation/test splits respect temporal
   and spatial boundaries
3. Missing data documentation - missing values are documented, not imputed
   without justification
4. Feature and target definitions are documented per model category

Data Sources:
- IMD: Rainfall measurements (mm/day)
- NASA POWER: Evapotranspiration (mm/day), temperature (°C), humidity (%),
  wind speed (m/s), solar radiation (W/m²), pressure (kPa), humidity (kg/kg)
- NBSS&LUP ICAR: Soil type, depth, drainage, texture classes
- Bhuvan NRSC: Land use/land cover classes
- SRTM DEM: Elevation (m), slope (degrees), aspect (degrees)
- CGWB: Groundwater levels (m below ground level)
- India Water Portal: Administrative boundaries, watershed boundaries
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, KFold, TimeSeriesSplit
from sklearn.preprocessing import LabelEncoder, StandardScaler

from src.ontology.knowledge_graph import KnowledgeGraph


class DataPrepError(Exception):
    """Base exception for data preparation errors."""
    pass


@dataclass
class FeatureDefinition:
    """Definition of a feature used in AI modelling."""

    name: str
    source: str  # Data source (IMD, NASA POWER, NBSS&LUP, etc.)
    variable: str  # Variable name within source
    units: str
    description: str
    preprocessing: list[str]  # List of preprocessing steps applied
    missing_value_handling: str  # How missing values are handled


@dataclass
class TargetDefinition:
    """Definition of a target variable for AI modelling."""

    name: str
    source: str  # Data source
    variable: str  # Variable name within source
    units: str
    description: str
    aggregation: str  # How target is aggregated (e.g., "mean", "sum", "max")


@dataclass
class ModelDataSpec:
    """Complete data specification for an AI model."""

    model_id: str
    model_name: str
    category: str
    features: list[FeatureDefinition]
    targets: list[TargetDefinition]
    min_samples: int  # Minimum samples required
    temporal_resolution: str  # "daily", "monthly", "annual"
    spatial_resolution: str  # e.g., "pixel", "watershed", "station"
    train_test_split_method: str  # "temporal", "spatial", "random"
    data_leakage_prevention: list[str]  # Methods used to prevent leakage


@dataclass
class DatasetInfo:
    """Information about a prepared dataset."""

    model_id: str
    n_samples: int
    n_features: int
    n_targets: int
    feature_names: list[str]
    target_names: list[str]
    time_range: tuple[str, str] | None
    spatial_coverage: str
    missing_data_percentage: float
    train_size: int
    validation_size: int
    test_size: int
    split_method: str
    created_at: str


# ---------------------------------------------------------------------------
# Feature Definitions
# ---------------------------------------------------------------------------

RAINFALL_FEATURES = [
    FeatureDefinition(
        name="rainfall_daily_mm",
        source="IMD",
        variable="rainfall_daily",
        units="mm/day",
        description="Daily rainfall amount from IMD observations",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="rainfall_monthly_mm",
        source="IMD",
        variable="rainfall_monthly",
        units="mm/day",
        description="Monthly aggregated rainfall",
        preprocessing=["temporal_aggregation"],
        missing_value_handling="propagated",
    ),
    FeatureDefinition(
        name="rainfall_annual_mm",
        source="IMD",
        variable="rainfall_annual",
        units="mm/day",
        description="Annual aggregated rainfall",
        preprocessing=["temporal_aggregation"],
        missing_value_handling="propagated",
    ),
]

EVAPOTRANSPIRATION_FEATURES = [
    FeatureDefinition(
        name="evapotranspiration_daily_mm",
        source="NASA POWER",
        variable="evapotranspiration_daily",
        units="mm/day",
        description="Daily evapotranspiration from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="evapotranspiration_monthly_mm",
        source="NASA POWER",
        variable="evapotranspiration_monthly",
        units="mm/day",
        description="Monthly aggregated evapotranspiration",
        preprocessing=["temporal_aggregation"],
        missing_value_handling="propagated",
    ),
]

TEMPERATURE_FEATURES = [
    FeatureDefinition(
        name="temperature_daily_c",
        source="NASA POWER",
        variable="temperature_daily",
        units="degC",
        description="Daily temperature from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

HUMIDITY_FEATURES = [
    FeatureDefinition(
        name="humidity_daily_percent",
        source="NASA POWER",
        variable="humidity_daily",
        units="percent",
        description="Daily relative humidity from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

WIND_SPEED_FEATURES = [
    FeatureDefinition(
        name="wind_speed_daily_ms",
        source="NASA POWER",
        variable="wind_speed_daily",
        units="m/s",
        description="Daily wind speed from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

SOLAR_RADIATION_FEATURES = [
    FeatureDefinition(
        name="solar_radiation_daily_wm2",
        source="NASA POWER",
        variable="solar_radiation_daily",
        units="W/m²",
        description="Daily solar radiation from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

SURFACE_PRESSURE_FEATURES = [
    FeatureDefinition(
        name="surface_pressure_daily_kpa",
        source="NASA POWER",
        variable="surface_pressure_daily",
        units="kPa",
        description="Daily surface pressure from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

SPECIFIC_HUMIDITY_FEATURES = [
    FeatureDefinition(
        name="specific_humidity_daily_kgkg",
        source="NASA POWER",
        variable="specific_humidity_daily",
        units="kg/kg",
        description="Daily specific humidity from NASA POWER",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

SOIL_FEATURES = [
    FeatureDefinition(
        name="soil_texture_class",
        source="NBSS&LUP",
        variable="soil_texture_class",
        units="categorical",
        description="Soil texture class from NBSS&LUP",
        preprocessing=["categorical_encoding"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="soil_depth_class",
        source="NBSS&LUP",
        variable="soil_depth_class",
        units="categorical",
        description="Soil depth class from NBSS&LUP",
        preprocessing=["categorical_encoding"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="soil_drainage_class",
        source="NBSS&LUP",
        variable="soil_drainage_class",
        units="categorical",
        description="Soil drainage class from NBSS&LUP",
        preprocessing=["categorical_encoding"],
        missing_value_handling="identified_not_interpolated",
    ),
]

LAND_USE_FEATURES = [
    FeatureDefinition(
        name="land_use_class",
        source="Bhuvan NRSC",
        variable="land_use_class",
        units="categorical",
        description="Land use/land cover class from Bhuvan NRSC",
        preprocessing=["categorical_encoding"],
        missing_value_handling="identified_not_interpolated",
    ),
]

TERRAIN_FEATURES = [
    FeatureDefinition(
        name="elevation_m",
        source="SRTM DEM",
        variable="elevation",
        units="m",
        description="Elevation from SRTM DEM",
        preprocessing=["none"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="slope_degrees",
        source="SRTM DEM",
        variable="slope",
        units="degrees",
        description="Slope from SRTM DEM",
        preprocessing=["none"],
        missing_value_handling="identified_not_interpolated",
    ),
    FeatureDefinition(
        name="aspect_degrees",
        source="SRTM DEM",
        variable="aspect",
        units="degrees",
        description="Aspect from SRTM DEM",
        preprocessing=["none"],
        missing_value_handling="identified_not_interpolated",
    ),
]

GROUNDWATER_FEATURES = [
    FeatureDefinition(
        name="groundwater_level_m",
        source="CGWB",
        variable="groundwater_level",
        units="m",
        description="Groundwater level from CGWB observations",
        preprocessing=["missing_value_indication"],
        missing_value_handling="identified_not_interpolated",
    ),
]

# Target definitions
WATER_YIELD_TARGET = TargetDefinition(
    name="water_yield_mm",
    source="derived",
    variable="water_yield_daily",
    units="mm",
    description="Daily water yield prediction target",
    aggregation="daily_mean",
)

RUNOFF_TARGET = TargetDefinition(
    name="runoff_mm",
    source="derived",
    variable="runoff_daily",
    units="mm",
    description="Daily runoff prediction target",
    aggregation="daily_mean",
)

RECHARGE_TARGET = TargetDefinition(
    name="recharge_mm",
    source="derived",
    variable="recharge_daily",
    units="mm",
    description="Daily groundwater recharge prediction target",
    aggregation="daily_mean",
)

SUITABILITY_TARGET = TargetDefinition(
    name="suitability_class",
    source="derived",
    variable="suitability_class",
    units="categorical",
    description="Suitability classification for water harvesting structures",
    aggregation="per_location",
)


# ---------------------------------------------------------------------------
# Model Data Specification Builder
# ---------------------------------------------------------------------------

MODEL_DATA_SPECS: dict[str, ModelDataSpec] = {}


def _build_model_data_specs() -> dict[str, ModelDataSpec]:
    """Build model data specifications for all AI techniques.

    Returns
    -------
    dict[str, ModelDataSpec]
        Dictionary mapping model ID to ModelDataSpec.
    """
    specs: dict[str, ModelDataSpec] = {}

    # Water-yield prediction models
    specs["AI-001"] = ModelDataSpec(
        model_id="AI-001",
        model_name="LSTM",
        category="water_yield_prediction",
        features=[
            *RAINFALL_FEATURES,
            *EVAPOTRANSPIRATION_FEATURES,
        ],
        targets=[WATER_YIELD_TARGET],
        min_samples=365,  # At least one year of daily data
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_future_data_in_training",
        ],
    )
    specs["AI-002"] = ModelDataSpec(
        model_id="AI-002",
        model_name="GRU",
        category="water_yield_prediction",
        features=[
            *RAINFALL_FEATURES,
            *EVAPOTRANSPIRATION_FEATURES,
        ],
        targets=[WATER_YIELD_TARGET],
        min_samples=365,
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_future_data_in_training",
        ],
    )

    # Runoff modelling
    specs["AI-003"] = ModelDataSpec(
        model_id="AI-003",
        model_name="Random Forest",
        category="runoff_modelling",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *RAINFALL_FEATURES,
        ],
        targets=[RUNOFF_TARGET],
        min_samples=100,
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_spatial_leakage",
        ],
    )
    specs["AI-004"] = ModelDataSpec(
        model_id="AI-004",
        model_name="XGBoost",
        category="runoff_modelling",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *RAINFALL_FEATURES,
        ],
        targets=[RUNOFF_TARGET],
        min_samples=100,
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_spatial_leakage",
        ],
    )

    # Recharge modelling
    specs["AI-005"] = ModelDataSpec(
        model_id="AI-005",
        model_name="Random Forest",
        category="recharge_modelling",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *RAINFALL_FEATURES,
        ],
        targets=[RECHARGE_TARGET],
        min_samples=100,
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_spatial_leakage",
        ],
    )
    specs["AI-006"] = ModelDataSpec(
        model_id="AI-006",
        model_name="XGBoost",
        category="recharge_modelling",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *RAINFALL_FEATURES,
        ],
        targets=[RECHARGE_TARGET],
        min_samples=100,
        temporal_resolution="daily",
        spatial_resolution="watershed",
        train_test_split_method="temporal",
        data_leakage_prevention=[
            "temporal_split_no_leakage",
            "no_spatial_leakage",
        ],
    )

    # Structure siting
    specs["AI-007"] = ModelDataSpec(
        model_id="AI-007",
        model_name="Genetic Algorithms",
        category="optimal_structure_siting",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *LAND_USE_FEATURES,
            *GROUNDWATER_FEATURES,
        ],
        targets=[SUITABILITY_TARGET],
        min_samples=50,
        temporal_resolution="static",
        spatial_resolution="watershed",
        train_test_split_method="spatial",
        data_leakage_prevention=[
            "spatial_split_no_leakage",
            "no_adjacent_pixels_in_train_test",
        ],
    )
    specs["AI-008"] = ModelDataSpec(
        model_id="AI-008",
        model_name="Reinforcement Learning",
        category="optimal_structure_siting",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *LAND_USE_FEATURES,
            *GROUNDWATER_FEATURES,
        ],
        targets=[SUITABILITY_TARGET],
        min_samples=50,
        temporal_resolution="static",
        spatial_resolution="watershed",
        train_test_split_method="spatial",
        data_leakage_prevention=[
            "spatial_split_no_leakage",
            "no_adjacent_pixels_in_train_test",
        ],
    )

    # Suitability classification
    specs["AI-009"] = ModelDataSpec(
        model_id="AI-009",
        model_name="CNN",
        category="suitability_classification",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *LAND_USE_FEATURES,
            *GROUNDWATER_FEATURES,
        ],
        targets=[SUITABILITY_TARGET],
        min_samples=100,
        temporal_resolution="static",
        spatial_resolution="raster_pixel",
        train_test_split_method="spatial",
        data_leakage_prevention=[
            "spatial_split_no_leakage",
            "no_adjacent_pixels_in_train_test",
        ],
    )
    specs["AI-010"] = ModelDataSpec(
        model_id="AI-010",
        model_name="Decision Trees",
        category="suitability_classification",
        features=[
            *SOIL_FEATURES,
            *TERRAIN_FEATURES,
            *LAND_USE_FEATURES,
            *GROUNDWATER_FEATURES,
        ],
        targets=[SUITABILITY_TARGET],
        min_samples=100,
        temporal_resolution="static",
        spatial_resolution="raster_pixel",
        train_test_split_method="spatial",
        data_leakage_prevention=[
            "spatial_split_no_leakage",
            "no_adjacent_pixels_in_train_test",
        ],
    )

    return specs


MODEL_DATA_SPECS = _build_model_data_specs()


def get_model_data_spec(model_id: str) -> ModelDataSpec:
    """Get data specification for a model.

    Parameters
    ----------
    model_id : str
        Model ID (e.g., "AI-001").

    Returns
    -------
    ModelDataSpec
        Model data specification.

    Raises
    ------
    KeyError
        If model_id is not found.
    """
    if model_id not in MODEL_DATA_SPECS:
        raise KeyError(f"Model ID '{model_id}' not found in data specs")
    return MODEL_DATA_SPECS[model_id]


def get_all_model_data_specs() -> dict[str, ModelDataSpec]:
    """Get all model data specifications.

    Returns
    -------
    dict[str, ModelDataSpec]
        Dictionary mapping model ID to ModelDataSpec.
    """
    return MODEL_DATA_SPECS


# ---------------------------------------------------------------------------
# Feature Extraction Functions
# ---------------------------------------------------------------------------

def extract_rainfall_features(
    kg,  # KnowledgeGraph - imported lazily to avoid circular import
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    """Extract rainfall features from knowledge graph.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.
    start_date : str, optional
        Start date in ISO format.
    end_date : str, optional
        End date in ISO format.

    Returns
    -------
    pd.DataFrame
        DataFrame with rainfall features.

    Raises
    ------
    DataPrepError
        If no rainfall data is available.
    """
    # This is a placeholder that would query the knowledge graph
    # In practice, this would query the RDF graph for rainfall observations
    # and return a DataFrame with rainfall features.
    raise DataPrepError(
        "Rainfall feature extraction requires genuine IMD data in the "
        "knowledge graph. No genuine data has been downloaded yet."
    )


def extract_soil_features(
    kg: KnowledgeGraph,
) -> pd.DataFrame:
    """Extract soil features from knowledge graph.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.

    Returns
    -------
    pd.DataFrame
        DataFrame with soil features.

    Raises
    ------
    DataPrepError
        If no soil data is available.
    """
    raise DataPrepError(
        "Soil feature extraction requires genuine NBSS&LUP data in the "
        "knowledge graph. No genuine data has been downloaded yet."
    )


def extract_terrain_features(
    kg: KnowledgeGraph,
) -> pd.DataFrame:
    """Extract terrain features from knowledge graph.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.

    Returns
    -------
    pd.DataFrame
        DataFrame with terrain features.

    Raises
    ------
    DataPrepError
        If no SRTM DEM data is available.
    """
    raise DataPrepError(
        "Terrain feature extraction requires genuine SRTM DEM data in the "
        "knowledge graph. No genuine data has been downloaded yet."
    )


def extract_land_use_features(
    kg: KnowledgeGraph,
) -> pd.DataFrame:
    """Extract land use features from knowledge graph.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.

    Returns
    -------
    pd.DataFrame
        DataFrame with land use features.

    Raises
    ------
    DataPrepError
        If no Bhuvan NRSC data is available.
    """
    raise DataPrepError(
        "Land use feature extraction requires genuine Bhuvan NRSC data in "
        "the knowledge graph. No genuine data has been downloaded yet."
    )


def extract_groundwater_features(
    kg: KnowledgeGraph,
) -> pd.DataFrame:
    """Extract groundwater features from knowledge graph.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.

    Returns
    -------
    pd.DataFrame
        DataFrame with groundwater features.

    Raises
    ------
    DataPrepError
        If no CGWB data is available.
    """
    raise DataPrepError(
        "Groundwater feature extraction requires genuine CGWB data in the "
        "knowledge graph. No genuine data has been downloaded yet."
    )


# ---------------------------------------------------------------------------
# Dataset Preparation
# ---------------------------------------------------------------------------

def prepare_model_dataset(
    kg: KnowledgeGraph,
    model_id: str,
) -> tuple[pd.DataFrame, pd.Series, ModelDataSpec]:
    """Prepare a complete dataset for model training.

    Parameters
    ----------
    kg : KnowledgeGraph
        Knowledge graph instance.
    model_id : str
        Model ID (e.g., "AI-001").

    Returns
    -------
    tuple of (pd.DataFrame, pd.Series, ModelDataSpec)
        Features DataFrame, target Series, and model data spec.

    Raises
    ------
    DataPrepError
        If data is not available or insufficient.
    """
    model_spec = get_model_data_spec(model_id)

    # Check if we have genuine data for each feature source
    # This is a placeholder - in practice, we would query the knowledge graph
    raise DataPrepError(
        f"Dataset preparation for {model_id} requires genuine data from "
        f"multiple sources. No genuine data has been downloaded yet. "
        f"Required sources: {', '.join(set(f.source for f in model_spec.features))}"
    )


def create_train_val_test_split(
    X: pd.DataFrame,
    y: pd.Series,
    split_method: str = "temporal",
    test_size: float = 0.2,
    validation_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Create train/validation/test split with data leakage prevention.

    Parameters
    ----------
    X : pd.DataFrame
        Feature matrix.
    y : pd.Series
        Target variable.
    split_method : str
        Split method: "temporal", "spatial", or "random".
    test_size : float
        Fraction of data for testing.
    validation_size : float
        Fraction of training data for validation.
    random_state : int
        Random seed for reproducibility.

    Returns
    -------
    dict
        Dictionary with train/val/test splits.

    Raises
    ------
    DataPrepError
        If split method is not supported or data is insufficient.
    """
    if len(X) == 0:
        raise DataPrepError(
            "Cannot split empty dataset. No data available for training."
        )

    if split_method == "temporal":
        return _temporal_split(X, y, test_size, validation_size)
    elif split_method == "spatial":
        return _spatial_split(X, y, test_size, validation_size)
    elif split_method == "random":
        return _random_split(X, y, test_size, validation_size, random_state)
    else:
        raise DataPrepError(
            f"Unsupported split method: {split_method}. "
            f"Supported methods: 'temporal', 'spatial', 'random'."
        )


def _temporal_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float,
    validation_size: float,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Temporal split - assumes data is sorted by time."""
    n = len(X)
    test_size_n = int(n * test_size)
    val_size_n = int((n - test_size_n) * validation_size)

    train_end = n - test_size_n - val_size_n
    val_end = train_end + val_size_n

    X_train = X.iloc[:train_end]
    y_train = y.iloc[:train_end]
    X_val = X.iloc[train_end:val_end]
    y_val = y.iloc[train_end:val_end]
    X_test = X.iloc[val_end:]
    y_test = y.iloc[val_end:]

    return {
        "X_train": X_train,
        "y_train": y_train,
        "X_val": X_val,
        "y_val": y_val,
        "X_test": X_test,
        "y_test": y_test,
    }


def _spatial_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float,
    validation_size: float,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Spatial split - assumes spatial grouping information is available."""
    # This would require spatial grouping information (e.g., watershed ID)
    # For now, raise an error as we need spatial grouping info
    raise DataPrepError(
        "Spatial split requires spatial grouping information (e.g., "
        "watershed ID) that is not available in the feature matrix."
    )


def _random_split(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float,
    validation_size: float,
    random_state: int,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Random split - NOT recommended for time series data."""
    from sklearn.model_selection import train_test_split

    X_temp, X_test, y_temp, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
    val_size_adjusted = validation_size / (1 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_temp, y_temp, test_size=val_size_adjusted,
        random_state=random_state
    )

    return {
        "X_train": X_train,
        "y_train": y_train,
        "X_val": X_val,
        "y_val": y_val,
        "X_test": X_test,
        "y_test": y_test,
    }


def create_dataset_info(
    model_id: str,
    X: pd.DataFrame,
    y: pd.Series,
    split_result: dict[str, pd.DataFrame | pd.Series],
) -> dict[str, Any]:
    """Create dataset information record.

    Parameters
    ----------
    model_id : str
        Model ID.
    X : pd.DataFrame
        Feature matrix.
    y : pd.Series
        Target variable.
    split_result : dict
        Result from train/validation/test split.

    Returns
    -------
    dict
        Dataset information dictionary.
    """
    return {
        "model_id": model_id,
        "n_samples": len(X),
        "n_features": X.shape[1],
        "n_targets": 1,
        "feature_names": list(X.columns),
        "target_names": [y.name],
        "time_range": None,  # Would be populated from actual data
        "spatial_coverage": "watershed",  # Would be populated from actual data
        "missing_data_percentage": float(X.isnull().sum().sum() / X.size),
        "train_size": len(split_result["X_train"]),
        "validation_size": len(split_result["X_val"]),
        "test_size": len(split_result["X_test"]),
        "split_method": "temporal",  # Would be configurable
        "created_at": str(pd.Timestamp.utcnow()),
    }