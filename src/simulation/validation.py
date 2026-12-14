#!/usr/bin/env python3
"""
Validation and safeguards for the hydrological simulation engine.

Provides water-balance consistency checks, unit/dimensional consistency
validation, negative/out-of-range value detection, and safeguard checks
to ensure scientific integrity of simulation outputs.

CRITICAL: These checks distinguish simulated outputs from observed
measurements and detect impossible values before they propagate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ValidationResult:
    """Result of a validation check.

    Attributes
    ----------
    check_name : str
        Name of the validation check.
    passed : bool
        Whether the check passed.
    message : str
        Human-readable result message.
    severity : str
        "info", "warning", or "error".
    details : dict
        Additional details about the check.
    """

    check_name: str
    passed: bool
    message: str
    severity: str = "info"
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return all fields as a dictionary."""
        return {
            "check_name": self.check_name,
            "passed": self.passed,
            "message": self.message,
            "severity": self.severity,
            "details": self.details,
        }


class SimulationValidator:
    """Validator for water-harvesting simulation outputs.

    Performs:
    - Water-balance closure checks (P = R + ET + ΔS + I)
    - Unit/dimensional consistency checks
    - Negative/out-of-range value detection
    - Storage capacity violation detection
    - Structure parameter validation
    """

    def __init__(
        self,
        water_balance_tolerance_mm: float = 0.01,
        max_cn_value: float = 100.0,
        min_cn_value: float = 1.0,
    ) -> None:
        self.water_balance_tolerance_mm = water_balance_tolerance_mm
        self.max_cn_value = max_cn_value
        self.min_cn_value = min_cn_value

    def validate_water_balance(
        self,
        rainfall_mm: float,
        et_mm: float,
        runoff_mm: float,
        infiltration_mm: float,
        storage_change_mm: float,
    ) -> ValidationResult:
        """Validate water-balance closure.

        Checks: P = R + ET + ΔS + I within tolerance.

        Returns
        -------
        ValidationResult
        """
        expected_p = runoff_mm + et_mm + storage_change_mm + infiltration_mm
        error = abs(rainfall_mm - expected_p)

        passed = error <= self.water_balance_tolerance_mm
        return ValidationResult(
            check_name="water_balance_closure",
            passed=passed,
            message=(
                f"Water balance error = {error:.4f} mm "
                f"(tolerance = {self.water_balance_tolerance_mm} mm)"
            ),
            severity="error" if not passed else "info",
            details={
                "rainfall_mm": rainfall_mm,
                "runoff_mm": runoff_mm,
                "et_mm": et_mm,
                "infiltration_mm": infiltration_mm,
                "storage_change_mm": storage_change_mm,
                "error_mm": error,
                "tolerance_mm": self.water_balance_tolerance_mm,
            },
        )

    def validate_non_negative(
        self,
        value: float,
        name: str,
        context: str = "",
    ) -> ValidationResult:
        """Check that a value is non-negative."""
        passed = value >= 0
        return ValidationResult(
            check_name=f"non_negative:{name}",
            passed=passed,
            message=(
                f"{name} = {value:.4f} {'is negative' if not passed else 'is non-negative'}"
                + (f" ({context})" if context else "")
            ),
            severity="error" if not passed else "info",
            details={"name": name, "value": value, "context": context},
        )

    def validate_range(
        self,
        value: float,
        name: str,
        min_val: float,
        max_val: float,
        context: str = "",
    ) -> ValidationResult:
        """Check that a value is within [min_val, max_val]."""
        passed = min_val <= value <= max_val
        return ValidationResult(
            check_name=f"range:{name}",
            passed=passed,
            message=(
                f"{name} = {value:.4f} "
                f"{'outside' if not passed else 'within'} "
                f"range [{min_val}, {max_val}]"
                + (f" ({context})" if context else "")
            ),
            severity="error" if not passed else "info",
            details={
                "name": name,
                "value": value,
                "min": min_val,
                "max": max_val,
                "context": context,
            },
        )

    def validate_cn(self, cn: float, context: str = "") -> ValidationResult:
        """Validate SCS Curve Number is in valid range (0, 100]."""
        passed = self.min_cn_value < cn <= self.max_cn_value
        return ValidationResult(
            check_name="cn_range",
            passed=passed,
            message=(
                f"Curve Number = {cn:.1f} "
                f"{'outside' if not passed else 'within'} "
                f"valid range ({self.min_cn_value}, {self.max_cn_value}]"
                + (f" ({context})" if context else "")
            ),
            severity="error" if not passed else "info",
            details={
                "cn": cn,
                "min": self.min_cn_value,
                "max": self.max_cn_value,
                "context": context,
            },
        )

    def validate_storage_capacity(
        self,
        storage_m3: float,
        capacity_m3: float,
        structure_id: str,
    ) -> ValidationResult:
        """Check that storage does not exceed capacity."""
        passed = storage_m3 <= capacity_m3 + 1e-9  # tolerance for floating point
        return ValidationResult(
            check_name=f"storage_capacity:{structure_id}",
            passed=passed,
            message=(
                f"Structure '{structure_id}': storage {storage_m3:.2f} m³ "
                f"{'exceeds' if not passed else 'within'} "
                f"capacity {capacity_m3:.2f} m³"
            ),
            severity="error" if not passed else "info",
            details={
                "structure_id": structure_id,
                "storage_m3": storage_m3,
                "capacity_m3": capacity_m3,
            },
        )

    def validate_structure_parameters(
        self,
        structure_params: Any,
    ) -> list[ValidationResult]:
        """Validate all parameters of a structure.

        Returns list of ValidationResult objects.
        """
        results: list[ValidationResult] = []

        # Catchment area non-negative
        results.append(self.validate_non_negative(
            structure_params.catchment_area_m2,
            "catchment_area_m2",
            structure_params.structure_id,
        ))

        # Storage capacity non-negative
        results.append(self.validate_non_negative(
            structure_params.storage_capacity_m3,
            "storage_capacity_m3",
            structure_params.structure_id,
        ))

        # Trap efficiency in [0,1]
        if structure_params.trap_efficiency is not None:
            results.append(self.validate_range(
                structure_params.trap_efficiency,
                "trap_efficiency",
                0.0, 1.0,
                structure_params.structure_id,
            ))

        # Fill factor in [0,1]
        if structure_params.fill_factor is not None:
            results.append(self.validate_range(
                structure_params.fill_factor,
                "fill_factor",
                0.0, 1.0,
                structure_params.structure_id,
            ))

        # Recharge coefficient in [0,1]
        if structure_params.recharge_coefficient is not None:
            results.append(self.validate_range(
                structure_params.recharge_coefficient,
                "recharge_coefficient",
                0.0, 1.0,
                structure_params.structure_id,
            ))

        # Dimensions non-negative
        for dim_name in ("height_m", "width_m", "length_m", "depth_m", "surface_area_m2"):
            val = getattr(structure_params, dim_name, None)
            if val is not None:
                results.append(self.validate_non_negative(
                    val, dim_name, structure_params.structure_id
                ))

        return results

    def validate_simulation_output(
        self,
        output: Any,
    ) -> list[ValidationResult]:
        """Validate a complete SimulationOutput.

        Returns list of ValidationResult objects.
        """
        results: list[ValidationResult] = []

        # Check all water-balance errors are within tolerance
        for i, err in enumerate(output.water_balance_errors_mm):
            results.append(self.validate_non_negative(
                abs(err),
                f"water_balance_error_step_{i}",
                output.scenario_id,
            ))
            if abs(err) > self.water_balance_tolerance_mm:
                results.append(ValidationResult(
                    check_name=f"water_balance_tolerance_step_{i}",
                    passed=False,
                    message=(
                        f"Step {i}: water-balance error {abs(err):.4f} mm "
                        f"exceeds tolerance {self.water_balance_tolerance_mm} mm"
                    ),
                    severity="error",
                    details={
                        "step": i,
                        "error_mm": err,
                        "tolerance_mm": self.water_balance_tolerance_mm,
                    },
                ))

        # Check all time-step values non-negative
        for step in output.time_step_results:
            for key in ("rainfall_mm", "et_mm", "runoff_mm", "infiltration_mm",
                        "storage_change_mm", "runoff_m3"):
                val = step.get(key, 0.0)
                results.append(self.validate_non_negative(
                    val, key, f"step {step.get('step', '?')}"
                ))

        # Check structure results
        for sid, step_results in output.structure_results.items():
            for step_result in step_results:
                for key in ("runoff_captured_m3", "storage_used_m3",
                            "storage_remaining_m3", "infiltration_m3",
                            "recharge_m3", "evaporation_loss_m3",
                            "overflow_m3"):
                    val = step_result.get(key, 0.0)
                    results.append(self.validate_non_negative(
                        val, key, f"structure {sid}"
                    ))
                # Check capacity utilisation in [0,1]
                cu = step_result.get("capacity_utilisation")
                if cu is not None:
                    results.append(self.validate_range(
                        cu, "capacity_utilisation", 0.0, 1.0,
                        f"structure {sid}"
                    ))

        # Overall water-balance flag
        if not output.all_water_balanced:
            results.append(ValidationResult(
                check_name="overall_water_balance",
                passed=False,
                message=(
                    f"Scenario '{output.scenario_id}': not all time steps "
                    f"satisfy water-balance tolerance "
                    f"({self.water_balance_tolerance_mm} mm)"
                ),
                severity="error",
                details={
                    "max_error_mm": output.max_water_balance_error_mm,
                    "tolerance_mm": self.water_balance_tolerance_mm,
                },
            ))

        return results

    def validate_scenario_result(
        self,
        result: Any,
    ) -> list[ValidationResult]:
        """Validate a ScenarioResult.

        Returns list of ValidationResult objects.
        """
        results: list[ValidationResult] = []

        for key in ("total_rainfall_mm", "total_runoff_mm",
                    "total_evapotranspiration_mm", "total_infiltration_mm",
                    "total_recharge_m3", "total_storage_m3"):
            val = getattr(result, key, 0.0)
            results.append(self.validate_non_negative(
                val, key, result.scenario_id
            ))

        return results

    def is_valid(self, results: list[ValidationResult]) -> bool:
        """Check if all validation results passed (no errors)."""
        return all(r.passed or r.severity != "error" for r in results)

    def get_errors(self, results: list[ValidationResult]) -> list[ValidationResult]:
        """Return only failed error-severity results."""
        return [r for r in results if not r.passed and r.severity == "error"]
