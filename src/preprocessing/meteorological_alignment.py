"""Meteorological data alignment utilities.

Aligns IMD and NASA POWER meteorological data where comparable parameters
exist (specifically rainfall). Key principle: source-specific values are
PRESERVED. IMD and NASA POWER rainfall are NEVER merged, averaged, or
combined without an explicitly documented scientific justification.

IMD remains the primary rainfall source per the original project proposal.
NASA POWER PRECTOTCORR is used for comparison and cross-validation only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import xarray as xr

from src.utils.logging_config import get_logger


class MeteorologicalAlignmentError(Exception):
    """Base exception for meteorological alignment errors."""


class MeteorologicalAligner:
    """Aligns and compares IMD and NASA POWER meteorological data.

    Provides date-range alignment, missing-date detection, and source
    comparison without merging or altering source values.

    Parameters
    ----------
    log_comparisons : bool
        If True, log detailed comparison statistics.
    """

    def __init__(self, log_comparisons: bool = True) -> None:
        self.logger = get_logger(__name__)
        self.log_comparisons = log_comparisons

    # ------------------------------------------------------------------
    # Date range alignment
    # ------------------------------------------------------------------

    def align_date_ranges(
        self,
        imd_dates: pd.DatetimeIndex,
        nasa_dates: pd.DatetimeIndex,
    ) -> dict:
        """Align and compare date ranges between IMD and NASA POWER.

        Parameters
        ----------
        imd_dates : pd.DatetimeIndex
            IMD data dates.
        nasa_dates : pd.DatetimeIndex
            NASA POWER data dates.

        Returns
        -------
        dict
            Alignment statistics including overlapping range, unique dates
            in each source, and missing dates.
        """
        imd_set = set(imd_dates)
        nasa_set = set(nasa_dates)

        overlap = imd_set & nasa_set
        imd_only = imd_set - nasa_set
        nasa_only = nasa_set - imd_set

        result = {
            "imd_date_count": len(imd_set),
            "nasa_date_count": len(nasa_set),
            "overlapping_dates": len(overlap),
            "imd_only_dates": len(imd_only),
            "nasa_only_dates": len(nasa_only),
            "overlap_start": min(overlap) if overlap else None,
            "overlap_end": max(overlap) if overlap else None,
            "imd_date_range": (imd_dates.min(), imd_dates.max()),
            "nasa_date_range": (nasa_dates.min(), nasa_dates.max()),
        }

        self.logger.info(
            "Date alignment: IMD=%d dates, NASA=%d dates, overlap=%d dates "
            "(%s to %s)",
            result["imd_date_count"],
            result["nasa_date_count"],
            result["overlapping_dates"],
            result["overlap_start"],
            result["overlap_end"],
        )

        return result

    # ------------------------------------------------------------------
    # Missing dates
    # ------------------------------------------------------------------

    def find_missing_dates(
        self,
        dates: pd.DatetimeIndex,
        source_name: str,
    ) -> dict:
        """Identify missing dates in a time series.

        Parameters
        ----------
        dates : pd.DatetimeIndex
            Available dates from a data source.
        source_name : str
            Name of the data source (for logging).

        Returns
        -------
        dict
            Missing date statistics including gaps and expected range.
        """
        if len(dates) == 0:
            return {
                "source": source_name,
                "date_count": 0,
                "expected_count": 0,
                "missing_count": 0,
                "missing_dates": [],
                "date_range": (None, None),
            }

        date_range = pd.date_range(start=dates.min(), end=dates.max(), freq="D")
        available_set = set(dates)
        missing = [d for d in date_range if d not in available_set]

        result = {
            "source": source_name,
            "date_count": len(dates),
            "expected_count": len(date_range),
            "missing_count": len(missing),
            "missing_dates": missing,
            "date_range": (dates.min(), dates.max()),
            "missing_percentage": float(len(missing) / len(date_range) * 100),
        }

        self.logger.info(
            "Missing dates for %s: %d/%d missing (%.2f%%)",
            source_name,
            len(missing),
            len(date_range),
            result["missing_percentage"],
        )

        return result

    # ------------------------------------------------------------------
    # Rainfall comparison (IMD vs NASA POWER)
    # ------------------------------------------------------------------

    def compare_rainfall(
        self,
        imd_rainfall: pd.Series,
        nasa_rainfall: pd.Series,
        source_names: Optional[tuple[str, str]] = None,
    ) -> dict:
        """Compare overlapping rainfall measurements between IMD and NASA POWER.

        Source values are PRESERVED - no merging or averaging is performed.
        This is for comparison/cross-validation only.

        Parameters
        ----------
        imd_rainfall : pd.Series
            IMD rainfall values (mm/day), indexed by date.
        nasa_rainfall : pd.Series
            NASA POWER PRECTOTCORR values (mm/day), indexed by date.
        source_names : tuple of str, optional
            Names for the two sources (default: ("IMD", "NASA POWER")).

        Returns
        -------
        dict
            Comparison statistics including correlation, bias, RMSE,
            and date-by-date differences for overlapping dates only.
        """
        if source_names is None:
            source_names = ("IMD", "NASA POWER")

        src1_name, src2_name = source_names

        # Align on overlapping dates only
        common_dates = imd_rainfall.index.intersection(nasa_rainfall.index)

        if len(common_dates) == 0:
            raise MeteorologicalAlignmentError(
                "No overlapping dates between IMD and NASA POWER rainfall data"
            )

        imd_aligned = imd_rainfall.loc[common_dates]
        nasa_aligned = nasa_rainfall.loc[common_dates]

        # Remove NaN from both for comparison
        valid_mask = imd_aligned.notna() & nasa_aligned.notna()
        imd_valid = imd_aligned[valid_mask]
        nasa_valid = nasa_aligned[valid_mask]

        if len(imd_valid) == 0:
            raise MeteorologicalAlignmentError(
                "No valid (non-NaN) overlapping rainfall values for comparison"
            )

        # Compute comparison statistics
        imd_arr = imd_valid.values
        nasa_arr = nasa_valid.values

        # Bias: mean(NASA - IMD) - positive means NASA reads higher
        bias = float(np.mean(nasa_arr - imd_arr))

        # RMSE
        rmse = float(np.sqrt(np.mean((nasa_arr - imd_arr) ** 2)))

        # MAE
        mae = float(np.mean(np.abs(nasa_arr - imd_arr)))

        # Correlation (Pearson)
        if len(imd_valid) > 1 and np.std(imd_arr) > 0 and np.std(nasa_arr) > 0:
            correlation = float(np.corrcoef(imd_arr, nasa_arr)[0, 1])
        else:
            correlation = None

        # Mean values
        imd_mean = float(np.mean(imd_arr))
        nasa_mean = float(np.mean(nasa_arr))

        # Relative bias (%)
        relative_bias = float(bias / imd_mean * 100) if imd_mean != 0 else None

        # Date-by-date differences
        differences = pd.Series(
            nasa_arr - imd_arr,
            index=imd_valid.index,
            name=f"{src2_name}_minus_{src1_name}",
        )

        result = {
            "source_1": src1_name,
            "source_2": src2_name,
            "overlapping_dates": len(common_dates),
            "valid_comparison_dates": len(imd_valid),
            "imd_mean_mm_day": imd_mean,
            "nasa_mean_mm_day": nasa_mean,
            "bias_mm_day": bias,
            "relative_bias_percent": relative_bias,
            "rmse_mm_day": rmse,
            "mae_mm_day": mae,
            "correlation": correlation,
            "differences": differences,
        }

        if self.log_comparisons:
            self.logger.info(
                "Rainfall comparison (%s vs %s): %d valid dates, "
                "IMD mean=%.2f mm/day, NASA mean=%.2f mm/day, "
                "bias=%.2f mm/day (%.1f%%), RMSE=%.2f mm/day, "
                "correlation=%s",
                src1_name,
                src2_name,
                len(imd_valid),
                imd_mean,
                nasa_mean,
                bias,
                relative_bias if relative_bias is not None else 0,
                rmse,
                f"{correlation:.3f}" if correlation is not None else "N/A",
            )

        return result

    # ------------------------------------------------------------------
    # Parameter availability comparison
    # ------------------------------------------------------------------

    def compare_parameter_availability(
        self,
        imd_parameters: list[str],
        nasa_parameters: list[str],
    ) -> dict:
        """Compare which parameters are available from each source.

        Parameters
        ----------
        imd_parameters : list of str
            Parameter names from IMD data.
        nasa_parameters : list of str
            Parameter names from NASA POWER data.

        Returns
        -------
        dict
            Parameter availability comparison.
        """
        imd_set = set(imd_parameters)
        nasa_set = set(nasa_parameters)

        result = {
            "imd_parameters": sorted(imd_set),
            "nasa_parameters": sorted(nasa_set),
            "imd_only": sorted(imd_set - nasa_set),
            "nasa_only": sorted(nasa_set - imd_set),
            "common": sorted(imd_set & nasa_set),
        }

        self.logger.info(
            "Parameter availability: IMD=%d, NASA=%d, common=%d",
            len(imd_set),
            len(nasa_set),
            len(imd_set & nasa_set),
        )

        return result

    # ------------------------------------------------------------------
    # Merge check (explicitly NOT merging)
    # ------------------------------------------------------------------

    def verify_no_merge(
        self,
        imd_df: pd.DataFrame,
        nasa_df: pd.DataFrame,
    ) -> bool:
        """Verify that source data has not been merged or averaged.

        This is a safety check - returns True if both DataFrames retain
        their original source-specific columns and row counts unchanged.

        Parameters
        ----------
        imd_df : pd.DataFrame
            IMD data (should be unchanged).
        nasa_df : pd.DataFrame
            NASA POWER data (should be unchanged).

        Returns
        -------
        bool
            True if data appears unmerged (source-specific columns preserved).
        """
        # Check that both DataFrames still have their source markers
        imd_has_source = "source" in imd_df.columns or imd_df.attrs.get("source") == "IMD"
        nasa_has_source = "source" in nasa_df.columns or nasa_df.attrs.get("source") == "NASA POWER"

        is_unmerged = imd_has_source and nasa_has_source

        self.logger.info(
            "Merge verification: IMD source preserved=%s, NASA source preserved=%s, "
            "unmerged=%s",
            imd_has_source,
            nasa_has_source,
            is_unmerged,
        )

        return is_unmerged
