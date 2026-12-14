#!/usr/bin/env python3
"""
Integration layer for the Dryland Water Harvesting project.

Connects AI models, ontology-based knowledge graph, and hydrological
simulation into a coherent system with full provenance tracking.

Provides:
- DataToAIAdapter: Prepare data from sources for AI model inputs
- AIToSimulationAdapter: Pass AI predictions into simulation engine
- SimulationToKGAdapter: Write simulation results to knowledge graph
- KGQueryAdapter: SPARQL queries for integrated results
- IntegratedPipeline: Orchestrate full end-to-end flow
- IntegratedResult: Aggregated result with provenance tracking
- ModelVersionRecord: Track AI model versions and configurations
- SimulationConfigurationRecord: Track simulation configurations
"""

from .integration_pipeline import (
    DH,
    DataProvenance,
    DataToAIAdapter,
    AIToSimulationAdapter,
    SimulationToKGAdapter,
    KGQueryAdapter,
    IntegratedPipeline,
    IntegratedResult,
    IntegrationStepResult,
    IntegrationStatus,
    ModelVersionRecord,
    SimulationConfigurationRecord,
    run_integrated_pipeline,
)

__all__ = [
    "DH",
    "DataProvenance",
    "DataToAIAdapter",
    "AIToSimulationAdapter",
    "SimulationToKGAdapter",
    "KGQueryAdapter",
    "IntegratedPipeline",
    "IntegratedResult",
    "IntegrationStepResult",
    "IntegrationStatus",
    "ModelVersionRecord",
    "SimulationConfigurationRecord",
    "run_integrated_pipeline",
]
