#!/usr/bin/env bash
#===============================================================================
# start.sh - Startup script for Dryland Water Harvesting Simulation Dashboard
#
# Usage:
#   ./scripts/start.sh [dashboard|validate|help]
#
# This script performs environment validation, creates required directories,
# and launches the Streamlit dashboard. It is designed to work both locally
# and inside a Docker container.
#
# Environment variables are read from .env (if present) or the environment.
# No secrets are hardcoded; all credentials must be provided via .env or env.
#===============================================================================
set -euo pipefail

#------------------------------------------------------------------------------
# Configuration
#------------------------------------------------------------------------------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
ENV_FILE="${PROJECT_ROOT}/.env"
ENV_EXAMPLE="${PROJECT_ROOT}/.env.example"
REQUIREMENTS_FILE="${PROJECT_ROOT}/requirements.txt"
STREAMLIT_PORT="${STREAMLIT_SERVER_PORT:-8501}"
STREAMLIT_ADDRESS="${STREAMLIT_SERVER_ADDRESS:-0.0.0.0}"

# Colors for terminal output (only if terminal supports it)
if [ -t 1 ]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[0;33m'
    BLUE='\033[0;34m'
    NC='\033[0m' # No Color
else
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    NC=''
fi

#------------------------------------------------------------------------------
# Helper functions
#------------------------------------------------------------------------------
log_info()  { echo -e "${BLUE}[INFO]${NC}  $*"; }
log_warn()  { echo -e "${YELLOW}[WARN]${NC}  $*"; }
log_error() { echo -e "${RED}[ERROR]${NC} $*"; }
log_success() { echo -e "${GREEN}[OK]${NC}   $*"; }

#------------------------------------------------------------------------------
# Environment validation
#------------------------------------------------------------------------------
check_python() {
    log_info "Checking Python installation..."
    if ! command -v python3 &>/dev/null; then
        log_error "Python 3 is not installed or not in PATH"
        return 1
    fi
    local py_version
    py_version=$(python3 --version 2>&1 | awk '{print $2}')
    log_success "Python ${py_version} found"
}

check_python_version() {
    local py_version
    py_version=$(python3 --version 2>&1 | awk '{print $2}')
    local major minor
    major=$(echo "${py_version}" | cut -d. -f1)
    minor=$(echo "${py_version}" | cut -d. -f2)
    if [ "${major}" -lt 3 ] || { [ "${major}" -eq 3 ] && [ "${minor}" -lt 11 ]; }; then
        log_error "Python 3.11+ is required, found ${py_version}"
        return 1
    fi
    log_success "Python version ${py_version} meets minimum requirement (3.11+)"
}

check_env_file() {
    log_info "Checking environment configuration..."
    if [ ! -f "${ENV_FILE}" ]; then
        log_warn ".env file not found. Copy .env.example to .env and configure:"
        log_warn "  cp .env.example .env"
        log_warn "  # Then edit .env with your API keys and credentials"
        return 1
    fi
    log_success ".env file found"
    return 0
}

check_required_dirs() {
    log_info "Checking required directories..."
    local dirs=(
        "${PROJECT_ROOT}/data"
        "${PROJECT_ROOT}/data/raw"
        "${PROJECT_ROOT}/data/processed"
        "${PROJECT_ROOT}/data/outputs"
        "${PROJECT_ROOT}/logs"
        "${PROJECT_ROOT}/reports"
        "${PROJECT_ROOT}/src"
        "${PROJECT_ROOT}/configs"
    )
    local missing=0
    for dir in "${dirs[@]}"; do
        if [ ! -d "${dir}" ]; then
            log_warn "Directory missing: ${dir} (will be created)"
            mkdir -p "${dir}" || {
                log_error "Failed to create directory: ${dir}"
                missing=1
            }
        fi
    done
    if [ "${missing}" -eq 0 ]; then
        log_success "All required directories exist"
    fi
    return "${missing}"
}

check_python_deps() {
    log_info "Checking Python dependencies..."
    local missing=0
    # Check critical packages
    for pkg in streamlit pandas numpy geopandas rasterio shapely pyproj rdflib pydantic python_dotenv; do
        if ! python3 -c "import ${pkg}" 2>/dev/null; then
            log_warn "Python package '${pkg}' is not installed"
            missing=1
        fi
    done
    if [ "${missing}" -eq 0 ]; then
        log_success "All required Python packages are installed"
    else
        log_warn "Some packages are missing. Install with:"
        log_warn "  pip install -r requirements.txt"
        log_warn "  pip install -r requirements-optional.txt  # for optional dependencies"
    fi
    return "${missing}"
}

check_config_files() {
    log_info "Checking configuration files..."
    local config_dir="${PROJECT_ROOT}/configs"
    local missing=0
    for cfg in settings.yaml data_sources.yaml model_config.yaml; do
        if [ ! -f "${config_dir}/${cfg}" ]; then
            log_warn "Config file missing: ${config_dir}/${cfg}"
            missing=1
        fi
    done
    if [ "${missing}" -eq 0 ]; then
        log_success "All configuration files are present"
    fi
    return "${missing}"
}

#------------------------------------------------------------------------------
# Main functions
#------------------------------------------------------------------------------
print_usage() {
    cat <<EOF
Usage: ${0} [command]

Commands:
  dashboard   Start the Streamlit dashboard (default)
  validate    Validate environment and dependencies only
  help        Show this help message

Environment variables:
  STREAMLIT_SERVER_PORT   Streamlit server port (default: 8501)
  STREAMLIT_SERVER_ADDRESS Streamlit server address (default: 0.0.0.0)

Environment file:
  ${ENV_FILE}  (copy from .env.example and configure)

Examples:
  ${0}                          # Start dashboard
  ${0} dashboard               # Start dashboard
  ${0} validate                # Validate environment only
EOF
}

run_dashboard() {
    log_info "Starting Dryland Water Harvesting Dashboard..."
    log_info "Dashboard will be available at: http://${STREAMLIT_ADDRESS}:${STREAMLIT_PORT}"
    log_info "Press Ctrl+C to stop"
    echo ""

    exec streamlit run src/dashboard/app.py \
        --server.port "${STREAMLIT_PORT}" \
        --server.address "${STREAMLIT_ADDRESS}" \
        --server.headless true \
        "${@}"
}

run_validation() {
    echo "============================================================"
    echo "  Dryland Water Harvesting - Environment Validation"
    echo "============================================================"
    echo ""

    local errors=0

    check_python || errors=$((errors + 1))
    echo ""
    check_python_version || errors=$((errors + 1))
    echo ""
    check_env_file || errors=$((errors + 1))
    echo ""
    check_required_dirs || errors=$((errors + 1))
    echo ""
    check_python_deps || errors=$((errors + 1))
    echo ""
    check_config_files || errors=$((errors + 1))
    echo ""

    echo "============================================================"
    if [ "${errors}" -eq 0 ]; then
        log_success "All validation checks passed"
        echo ""
        log_info "You can now start the dashboard with: ${0} dashboard"
        return 0
    else
        log_error "${errors} validation check(s) failed"
        echo ""
        log_info "Please fix the issues above before starting the dashboard"
        return 1
    fi
}

#------------------------------------------------------------------------------
# Main entry point
#------------------------------------------------------------------------------
main() {
    local command="${1:-dashboard}"

    case "${command}" in
        dashboard|start)
            run_validation || exit 1
            echo ""
            run_dashboard "${@:2}"
            ;;
        validate|check)
            run_validation
            ;;
        help|--help|-h)
            print_usage
            ;;
        *)
            log_error "Unknown command: ${command}"
            echo ""
            print_usage
            exit 1
            ;;
    esac
}

main "$@"
