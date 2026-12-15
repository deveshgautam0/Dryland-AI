# Dockerfile for Dryland Water Harvesting Simulation
# MSc Thesis project: AI-Based Sustainable Water Harvesting Simulation for Dryland Areas of India
#
# Build:  docker build -t dryland-water-harvesting .
# Run:    docker run -p 8501:8501 --env-file .env dryland-water-harvesting
#
# This image runs the Streamlit dashboard and simulation engine.
# No genuine data is included; data sources must be configured separately
# (see docs/data_sources.md and .env.example).

FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Streamlit configuration
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_ENABLE_CORS=false
ENV STREAMLIT_SERVER_ENABLE_XSRF=false

# Project home inside the container
WORKDIR /app

# System dependencies required by geopandas, rasterio, shapely, pyproj
# - libgdal-dev: GDAL C library (required by geopandas, rasterio, pyproj)
# - libgeos-dev: GEOS geometry library (required by shapely, geopandas)
# - proj-bin: PROJ cartographic projections library (required by pyproj, geopandas)
# - gdal-bin: GDAL command-line utilities
# - build-essential: compiler toolchain for building Python C extensions
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgdal-dev \
    libgeos-dev \
    proj-bin \
    gdal-bin \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements files first for better Docker layer caching
COPY requirements.txt requirements-optional.txt ./

# Install core Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy project source code
COPY . .

# Install the package in editable mode so `src` is importable
RUN pip install --no-cache-dir -e .

# Expose Streamlit port
EXPOSE 8501

# Create non-root user for running the application
RUN useradd -m -u 1000 dryland && \
    chown -R dryland:dryland /app && \
    mkdir -p /app/data/outputs /app/logs /app/reports && \
    chown -R dryland:dryland /app/data /app/logs /app/reports
USER dryland

# Health check: Streamlit exposes a health endpoint on port 8501
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Default entrypoint runs the Streamlit dashboard
ENTRYPOINT ["sh", "scripts/start.sh"]
CMD ["dashboard"]
