"""Reporting module for the Dryland Water Harvesting project.

Provides report generation, chart creation, and multi-format export
capabilities (CSV, GeoJSON, GeoTIFF, RDF, PDF).

All outputs are clearly marked as simulated outputs derived from synthetic
test fixtures — never presented as real observations.
"""

from .chart_generator import (
    ChartGenerator,
    create_rainfall_chart,
    create_scenario_comparison_chart,
    create_water_balance_chart,
)
from .exporters import (
    DataExporter,
    export_to_csv,
    export_to_geojson,
    export_to_geotiff,
    export_to_rdf,
)
from .report_generator import (
    ReportGenerator,
    ReportOutput,
    ReportSection,
    generate_report,
)

__all__ = [
    "ReportGenerator",
    "ReportOutput",
    "ReportSection",
    "generate_report",
    "ChartGenerator",
    "create_rainfall_chart",
    "create_scenario_comparison_chart",
    "create_water_balance_chart",
    "DataExporter",
    "export_to_csv",
    "export_to_geojson",
    "export_to_geotiff",
    "export_to_rdf",
]
