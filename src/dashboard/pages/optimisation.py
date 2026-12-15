"""Optimisation page for the Dryland Water Harvesting dashboard.

Runs Genetic Algorithm (AI-007) and Reinforcement Learning (AI-008)
optimisation for structure siting using the simulation engine for
fitness/reward evaluation.
"""

from __future__ import annotations

from typing import Any
import logging

import numpy as np
import pandas as pd
import streamlit as st

from src.simulation.optimisation import (
    Constraint,
    DecisionVariable,
    ObjectiveFunction,
    OptimisationProblem,
    default_structure_siting_problem,
)
from src.simulation.optimisation_engine import (
    DEFAULT_BUDGET_INR,
    DEFAULT_CHECK_DAM_COST_INR,
    DEFAULT_FARM_POND_COST_INR,
    GeneticAlgorithmOptimiser as EngineGA,
    RecommendationGenerator,
    ReinforcementLearningOptimiser as EngineRL,
    SimulationBasedFitnessEvaluator,
)
from src.simulation.simulation_engine import build_simulation_inputs
from src.simulation.water_balance import SoilGroup
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def render() -> None:
    """Render the optimisation page."""
    st.title("Optimisation")
    st.caption("Optimal water-harvesting structure siting using Genetic Algorithms and Reinforcement Learning.")

    st.divider()

    # Check prerequisites
    if not st.session_state.get("study_area_name"):
        st.warning(
            "No study area selected. Please go to 'Study Area' to select one "
            "before running optimisation."
        )
        return

    sa = st.session_state["study_area"]
    st.info(
        f"Study Area: {st.session_state['study_area_name']} — "
        f"{sa['catchment_area_km2']} km²"
    )

    # Synthetic climate data input
    st.subheader("Optimisation Inputs")
    st.caption("Synthetic rainfall and ET series for optimisation evaluation.")

    col1, col2 = st.columns(2)
    with col1:
        n_steps = st.number_input(
            "Number of Time Steps",
            min_value=5,
            max_value=365,
            value=10,
            step=1,
            key="opt_n_steps",
        )
    with col2:
        budget_inr = st.number_input(
            "Available Budget (INR)",
            min_value=10000.0,
            max_value=10000000.0,
            value=DEFAULT_BUDGET_INR,
            step=50000.0,
            key="opt_budget",
        )

    # Generate synthetic data
    np.random.seed(42)
    rainfall_series = np.random.uniform(0, 50, size=n_steps).round(1).tolist()
    et_series = np.random.uniform(0, 10, size=n_steps).round(1).tolist()

    # Build evaluator
    evaluator = SimulationBasedFitnessEvaluator(
        rainfall_mm_per_step=rainfall_series,
        et_mm_per_step=et_series,
        soil_group=SoilGroup(sa.get("soil_group", "C")),
        land_use=sa.get("land_use", "agricultural"),
        catchment_area_m2=sa["catchment_area_m2"],
        time_step_hr=24.0,
        check_dam_cost_inr=DEFAULT_CHECK_DAM_COST_INR,
        farm_pond_cost_inr=DEFAULT_FARM_POND_COST_INR,
    )

    # Build optimisation problem
    problem = default_structure_siting_problem()
    for var in problem.decision_variables:
        if var.name == "n_check_dams":
            var.min_value = 0
            var.max_value = 20
        elif var.name == "n_farm_ponds":
            var.min_value = 0
            var.max_value = 20

    st.divider()

    # Optimisation method selector
    st.subheader("Run Optimisation")
    opt_method = st.selectbox(
        "Optimisation Method:",
        options=["Genetic Algorithm (AI-007)", "Reinforcement Learning (AI-008)", "Both"],
        key="opt_method",
    )

    # Method-specific parameters
    if opt_method in ["Genetic Algorithm (AI-007)", "Both"]:
        st.markdown("**Genetic Algorithm Parameters**")
        ga_col1, ga_col2, ga_col3 = st.columns(3)
        with ga_col1:
            ga_population = st.number_input("Population Size", min_value=10, max_value=200, value=20, step=5, key="ga_pop")
            ga_generations = st.number_input("Generations", min_value=10, max_value=500, value=20, step=5, key="ga_gen")
        with ga_col2:
            ga_crossover = st.number_input("Crossover Rate", min_value=0.0, max_value=1.0, value=0.7, step=0.1, key="ga_cross")
            ga_mutation = st.number_input("Mutation Rate", min_value=0.0, max_value=1.0, value=0.1, step=0.05, key="ga_mut")
        with ga_col3:
            ga_elitism = st.number_input("Elitism Count", min_value=0, max_value=10, value=2, step=1, key="ga_elitism")
            ga_seed = st.number_input("Random Seed", min_value=1, max_value=9999, value=42, step=1, key="ga_seed")

    if opt_method in ["Reinforcement Learning (AI-008)", "Both"]:
        st.markdown("**Reinforcement Learning Parameters**")
        rl_col1, rl_col2, rl_col3 = st.columns(3)
        with rl_col1:
            rl_episodes = st.number_input("Episodes", min_value=10, max_value=5000, value=50, step=10, key="rl_ep")
            rl_lr = st.number_input("Learning Rate", min_value=0.001, max_value=1.0, value=0.1, step=0.01, key="rl_lr")
        with rl_col2:
            rl_discount = st.number_input("Discount Factor", min_value=0.0, max_value=1.0, value=0.95, step=0.01, key="rl_disc")
            rl_explore = st.number_input("Exploration Rate", min_value=0.0, max_value=1.0, value=0.1, step=0.05, key="rl_explore")
        with rl_col3:
            rl_seed = st.number_input("Random Seed", min_value=1, max_value=9999, value=42, step=1, key="rl_seed")

    st.divider()

    # Run optimisation button
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("**Run Optimisation**")
        st.caption("Optimises structure siting using the simulation engine for fitness/reward evaluation.")
    with col2:
        run_button = st.button("Run Optimisation", type="primary", key="opt_run")

    if run_button:
        _run_optimisation(
            opt_method,
            problem,
            evaluator,
            n_steps,
            rainfall_series,
            et_series,
            sa,
            budget_inr,
            ga_population if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 20,
            ga_generations if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 20,
            ga_crossover if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 0.7,
            ga_mutation if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 0.1,
            ga_elitism if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 2,
            ga_seed if opt_method in ["Genetic Algorithm (AI-007)", "Both"] else 42,
            rl_episodes if opt_method in ["Reinforcement Learning (AI-008)", "Both"] else 50,
            rl_lr if opt_method in ["Reinforcement Learning (AI-008)", "Both"] else 0.1,
            rl_discount if opt_method in ["Reinforcement Learning (AI-008)", "Both"] else 0.95,
            rl_explore if opt_method in ["Reinforcement Learning (AI-008)", "Both"] else 0.1,
            rl_seed if opt_method in ["Reinforcement Learning (AI-008)", "Both"] else 42,
        )


def _run_optimisation(
    opt_method: str,
    problem: Any,
    evaluator: Any,
    n_steps: int,
    rainfall_series: list[float],
    et_series: list[float],
    sa: dict[str, Any],
    budget_inr: float,
    ga_population: int,
    ga_generations: int,
    ga_crossover: float,
    ga_mutation: float,
    ga_elitism: int,
    ga_seed: int,
    rl_episodes: int,
    rl_lr: float,
    rl_discount: float,
    rl_explore: float,
    rl_seed: int,
) -> None:
    """Run optimisation and display results."""
    st.divider()
    st.subheader("Optimisation Results")

    gen = None  # RecommendationGenerator

    if opt_method in ["Genetic Algorithm (AI-007)", "Both"]:
        st.markdown("### Genetic Algorithm (AI-007)")
        ga_progress = st.progress(0)
        ga_status = st.empty()

        try:
            ga_status.text("Running Genetic Algorithm...")
            ga = EngineGA(
                problem=problem,
                evaluator=evaluator,
                population_size=ga_population,
                generations=ga_generations,
                crossover_rate=ga_crossover,
                mutation_rate=ga_mutation,
                elitism_count=ga_elitism,
                random_seed=ga_seed,
                budget_inr=budget_inr,
            )
            ga_result = ga.optimise()

            ga_progress.progress(100)
            ga_status.text("GA optimisation complete!")

            _display_ga_result(ga_result)

            # Generate recommendation
            gen = gen or RecommendationGenerator()
            rec = gen.generate_from_ga_result(
                recommendation_id=f"rec_ga_{ga_seed}",
                result=ga_result,
                evaluator=evaluator,
                problem=problem,
            )
            _display_recommendation(rec)

        except Exception as exc:  # noqa: BLE001
            logger.exception("GA optimisation failed")
            st.error(f"GA optimisation failed: {exc}")

    if opt_method in ["Reinforcement Learning (AI-008)", "Both"]:
        st.markdown("### Reinforcement Learning (AI-008)")
        rl_progress = st.progress(0)
        rl_status = st.empty()

        try:
            rl_status.text("Running Reinforcement Learning...")
            rl = EngineRL(
                problem=problem,
                evaluator=evaluator,
                learning_rate=rl_lr,
                discount_factor=rl_discount,
                exploration_rate=rl_explore,
                n_episodes=rl_episodes,
                random_seed=rl_seed,
                budget_inr=budget_inr,
            )
            rl_result = rl.optimise()

            rl_progress.progress(100)
            rl_status.text("RL optimisation complete!")

            _display_rl_result(rl_result)

            # Generate recommendation
            gen = gen or RecommendationGenerator()
            rec = gen.generate_from_rl_result(
                recommendation_id=f"rec_rl_{rl_seed}",
                result=rl_result,
                evaluator=evaluator,
                problem=problem,
            )
            _display_recommendation(rec)

        except Exception as exc:  # noqa: BLE001
            logger.exception("RL optimisation failed")
            st.error(f"RL optimisation failed: {exc}")

    # Store results in session state
    if "opt_results" not in st.session_state:
        st.session_state["opt_results"] = []

    # Save results for comparison page
    if opt_method in ["Genetic Algorithm (AI-007)", "Both"]:
        st.session_state["opt_results"].append({
            "method": "genetic_algorithm",
            "timestamp": __import__("datetime").datetime.now().isoformat(),
            "budget_inr": budget_inr,
            "result": ga_result if 'ga_result' in dir() else None,
        })


def _display_ga_result(result: Any) -> None:
    """Display GA optimisation result."""
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Best Objective Value", f"{result.best_objective_value:.2f}")
    with col2:
        st.metric("Evaluations", result.n_evaluations)
    with col3:
        st.metric("Converged", "Yes" if result.converged else "No")

    st.markdown("**Best Solution:**")
    st.json(result.best_solution)

    st.markdown("**Objective Values:**")
    st.json(result.all_objective_values)

    if result.constraint_violations:
        st.warning(f"Constraint Violations: {', '.join(result.constraint_violations)}")
    else:
        st.success("All constraints satisfied.")


def _display_rl_result(result: Any) -> None:
    """Display RL optimisation result."""
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Best Objective Value", f"{result.best_objective_value:.2f}")
    with col2:
        st.metric("Evaluations", result.n_evaluations)
    with col3:
        st.metric("Converged", "Yes" if result.converged else "No")

    st.markdown("**Best Solution:**")
    st.json(result.best_solution)

    st.markdown("**Objective Values:**")
    st.json(result.all_objective_values)

    if result.constraint_violations:
        st.warning(f"Constraint Violations: {', '.join(result.constraint_violations)}")
    else:
        st.success("All constraints satisfied.")


def _display_recommendation(rec: Any) -> None:
    """Display structure siting recommendation."""
    st.divider()
    st.subheader("Structure Siting Recommendation")

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Method", rec.method)
        st.metric("Objective Value", f"{rec.objective_value:.2f}")
    with col2:
        st.metric("Simulated", "Yes" if rec.is_simulated else "No")

    st.markdown("**Suggested Structures:**")
    if rec.suggested_structures:
        st.dataframe(pd.DataFrame(rec.suggested_structures), use_container_width=True, hide_index=True)
    else:
        st.info("No structures recommended.")

    st.markdown("**Simulation Results:**")
    st.json(rec.simulation_results)

    st.markdown("**Constraints Considered:**")
    st.write(", ".join(rec.constraints_considered))

    if rec.constraint_violations:
        st.warning(f"Constraint Violations: {', '.join(rec.constraint_violations)}")

    st.divider()
    st.subheader("Limitations")
    for lim in rec.limitations:
        st.markdown(f"- {lim}")


# Allow running this page directly for testing
if __name__ == "__main__":
    render()
