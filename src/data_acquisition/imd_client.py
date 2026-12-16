"""IMD (India Meteorological Department) rainfall data client.

Provides access to IMD gridded daily rainfall data using imdlib.
Supports both local file ingestion (imdlib.open_data) and server download
where available (imdlib.get_data).

IMPORTANT: IMD data access is UNVERIFIED (see docs/data_sources.md).
imdlib.get_data() attempts to download directly from IMD's server, which
may fail without IMD registration or if the server is inaccessible.
imdlib.open_data() reads locally downloaded .grd files.

Raw data is never modified. All downloads go to data/raw/imd/.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Optional

import imdlib

from src.utils.logging_config import get_logger
from src.utils.path_manager import RAW_DIR, ensure_directory, project_path, raw_path


class IMDClientError(Exception):
    """Base exception for IMD client errors."""


class IMDDataNotAvailableError(IMDClientError):
    """Raised when requested IMD data is not available."""


class IMDClient:
    """Client for accessing IMD gridded daily rainfall data.

    Uses imdlib to read IMD binary (.grd) gridded rainfall data.
    Supports local file ingestion and server download where available.

    Parameters
    ----------
    data_dir : str or Path, optional
        Directory containing IMD .grd files. Defaults to data/raw/imd/.
    var_type : str
        IMD variable type. Must be "rain" for rainfall data.
    """

    def __init__(self, data_dir: Optional[str | Path] = None, var_type: str = "rain") -> None:
        self.logger = get_logger(__name__)
        self.var_type = var_type

        if var_type != "rain":
            raise ValueError(f"Only 'rain' variable type is supported, got: {var_type}")

        if data_dir is None:
            self.data_dir = RAW_DIR / "imd"
        else:
            self.data_dir = Path(data_dir)

        if not self.data_dir.exists():
            raise IMDClientError(
                f"IMD data directory does not exist: {self.data_dir}. "
                "Download IMD data first or place .grd files in this directory."
            )

        self.logger.info(
            "IMDClient initialized: data_dir=%s, var_type=%s",
            self.data_dir,
            self.var_type,
        )

    # ------------------------------------------------------------------
    # Download
    # ------------------------------------------------------------------

    def download(
        self,
        start_year: int,
        end_year: int,
        file_dir: Optional[str | Path] = None,
        fn_format: Optional[str] = None,
        proxies: Optional[dict] = None,
    ) -> imdlib.IMD:
        """Attempt to download IMD rainfall data via imdlib.get_data.

        This contacts the IMD server directly. Access may fail if IMD
        requires registration or if the server is inaccessible. On failure,
        raises IMDClientError with details.

        Parameters
        ----------
        start_year : int
            Starting year for download.
        end_year : int
            Ending year for download.
        file_dir : str or Path, optional
            Directory to cache downloaded files. Defaults to data/raw/imd/.
        fn_format : str, optional
            Filename format. None = IMD convention; 'yearwise' = <year>.grd.
        proxies : dict, optional
            Proxy configuration for the download.

        Returns
        -------
        imdlib.IMD
            IMD object containing the downloaded rainfall data.

        Raises
        ------
        IMDClientError
            If the download fails (server inaccessible, authentication required,
            data not available, etc.).
        """
        if file_dir is None:
            file_dir = self.data_dir
        else:
            file_dir = Path(file_dir)
            ensure_directory(file_dir)

        self.logger.info(
            "Attempting IMD download: start_year=%d, end_year=%d, file_dir=%s",
            start_year,
            end_year,
            file_dir,
        )

        try:
            imd_obj = imdlib.get_data(
                var_type=self.var_type,
                start_yr=start_year,
                end_yr=end_year,
                fn_format=fn_format,
                file_dir=str(file_dir),
                sub_dir=True,
                proxies=proxies,
            )
        except imdlib.DownloadError as exc:
            self.logger.error("IMD download failed: %s", exc)
            raise IMDClientError(
                f"IMD server download failed for years {start_year}-{end_year}: {exc}. "
                "IMD data access may require manual registration at the IMD portal, "
                "or files may need to be downloaded manually and placed in data/raw/imd/."
            ) from exc
        except imdlib.DataNotAvailableError as exc:
            self.logger.error("IMD data not available: %s", exc)
            raise IMDDataNotAvailableError(
                f"IMD rainfall data not available for years {start_year}-{end_year}: {exc}"
            ) from exc
        except Exception as exc:  # noqa: BLE001 - catch-all for unexpected server errors
            self.logger.error("Unexpected IMD download error: %s", exc)
            raise IMDClientError(
                f"Unexpected error downloading IMD data for years {start_year}-{end_year}: {exc}"
            ) from exc

        self.logger.info("IMD download completed successfully")
        return imd_obj

    # ------------------------------------------------------------------
    # Local file ingestion
    # ------------------------------------------------------------------

    def open_local(
        self,
        start_year: int,
        end_year: int,
        file_dir: Optional[str | Path] = None,
        fn_format: Optional[str] = None,
    ) -> imdlib.IMD:
        """Open locally stored IMD .grd files via imdlib.open_data.

        Parameters
        ----------
        start_year : int
            Starting year.
        end_year : int
            Ending year.
        file_dir : str or Path, optional
            Directory containing IMD .grd files. Defaults to data/raw/imd/.
        fn_format : str, optional
            Filename format used by the stored files.

        Returns
        -------
        imdlib.IMD
            IMD object containing the rainfall data.

        Raises
        ------
        IMDClientError
            If files are not found or cannot be read.
        IMDDataNotAvailableError
            If no data exists for the requested period.
        """
        if file_dir is None:
            file_dir = self.data_dir
        else:
            file_dir = Path(file_dir)

        if not file_dir.exists():
            raise IMDClientError(
                f"IMD data directory does not exist: {file_dir}. "
                "Download IMD data first or place .grd files in this directory."
            )

        self.logger.info(
            "Opening local IMD data: start_year=%d, end_year=%d, file_dir=%s",
            start_year,
            end_year,
            file_dir,
        )

        try:
            imd_obj = imdlib.open_data(
                var_type=self.var_type,
                start_yr=start_year,
                end_yr=end_year,
                fn_format=fn_format,
                file_dir=str(file_dir),
            )
        except imdlib.DataNotAvailableError as exc:
            self.logger.error("IMD local data not available: %s", exc)
            raise IMDDataNotAvailableError(
                f"IMD rainfall data not available locally for years {start_year}-{end_year}: {exc}"
            ) from exc
        except FileNotFoundError as exc:
            self.logger.error("IMD .grd files not found: %s", exc)
            raise IMDClientError(
                f"IMD .grd files not found in {file_dir} for years {start_year}-{end_year}: {exc}"
            ) from exc
        except Exception as exc:  # noqa: BLE001
            self.logger.error("Unexpected error opening local IMD data: %s", exc)
            raise IMDClientError(
                f"Unexpected error opening local IMD data for years {start_year}-{end_year}: {exc}"
            ) from exc

        self.logger.info("Local IMD data opened successfully")
        return imd_obj

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def list_available_files(self) -> list[Path]:
        """List .grd files in the data directory.

        Returns
        -------
        list of Path
            Paths to .grd files found under data_dir.
        """
        if not self.data_dir.exists():
            return []
        return sorted(self.data_dir.rglob("*.grd"))

    def validate_date_range(self, start_year: int, end_year: int) -> None:
        """Validate that the date range is sensible.

        Parameters
        ----------
        start_year : int
            Starting year.
        end_year : int
            Ending year.

        Raises
        ------
        ValueError
            If the date range is invalid.
        """
        current_year = datetime.now().year
        if start_year > end_year:
            raise ValueError(
                f"start_year ({start_year}) must be <= end_year ({end_year})"
            )
        if start_year < 1901:
            raise ValueError(
                f"start_year ({start_year}) must be >= 1901 (IMD gridded rainfall begins 1901)"
            )
        if end_year > current_year:
            raise ValueError(
                f"end_year ({end_year}) must be <= current year ({current_year})"
            )

    def get_data_dir(self) -> Path:
        """Return the data directory path."""
        return self.data_dir
