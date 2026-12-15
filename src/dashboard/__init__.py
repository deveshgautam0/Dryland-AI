"""Dashboard package for the Dryland Water Harvesting project.

Provides an interactive Streamlit dashboard for accessing the project's
implemented capabilities: data exploration, geographic visualization,
simulation execution, AI predictions, optimisation recommendations, and
result export.

CRITICAL DESIGN PRINCIPLES:
1. Keep the dashboard separate from underlying modelling/simulation logic.
   Use existing service and integration interfaces; do not duplicate
   scientific calculations inside the UI.
2. All outputs clearly tagged with provenance (observed / predicted /
   simulated). Never present synthetic data as real observations.
3. Validate user inputs; show progress and execution errors.
4. Explain missing data and unavailable functionality.
5. Do not display fabricated results to make the dashboard appear complete.
"""

from .app import main

__all__ = ["main"]
