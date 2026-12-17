"""Area 8 — Hydrological calculations tests.

Analytical examples (hand-worked, USDA NRCS TR-55 1986) plus property-based
checks over synthetic random inputs with a fixed seed.
"""

import numpy as np
import pytest

from src.simulation.water_balance import (
    scs_cn_initial_abstraction,
    scs_cn_potential_retention,
    scs_cn_runoff,
)

pytestmark = [pytest.mark.unit]


def test_scs_cn_cn75_p50_runoff_9_29():
    """CN=75, P=50 mm -> Q = 9.29 mm (hand-worked, TR-55).

    S  = (1000/75 - 10) inches * 25.4 = (13.333 - 10) * 25.4 = 84.667 mm
    Ia = 0.2 * S = 16.933 mm
    Q  = (P - Ia)^2 / (P - Ia + S)
       = (50 - 16.933)^2 / (50 - 16.933 + 84.667)
       = 1093.41 / 117.733
       = 9.29 mm
    """
    s = scs_cn_potential_retention(75.0)
    assert s == pytest.approx(84.667, abs=0.01)
    ia = scs_cn_initial_abstraction(s)
    assert ia == pytest.approx(16.933, abs=0.01)
    q = scs_cn_runoff(50.0, 75.0)
    assert q == pytest.approx(9.29, abs=0.01)


def test_scs_cn_runoff_never_negative():
    """Runoff is never negative for any non-negative rainfall and CN."""
    rng = np.random.default_rng(1234)
    for _ in range(200):
        p = float(rng.uniform(0, 200))
        cn = float(rng.uniform(30, 98))
        q = scs_cn_runoff(p, cn)
        assert q >= 0.0


def test_scs_cn_runoff_never_exceeds_rainfall():
    """Runoff never exceeds rainfall (mass conservation)."""
    rng = np.random.default_rng(1234)
    for _ in range(200):
        p = float(rng.uniform(0, 200))
        cn = float(rng.uniform(30, 98))
        q = scs_cn_runoff(p, cn)
        assert q <= p + 1e-9


def test_scs_cn_zero_rainfall_gives_zero_runoff():
    """Zero rainfall gives zero runoff and zero retention use."""
    assert scs_cn_runoff(0.0, 75.0) == 0.0
    assert scs_cn_runoff(0.0, 50.0) == 0.0


def test_scs_cn_rainfall_below_initial_abstraction_gives_zero():
    """Rainfall <= initial abstraction gives zero runoff."""
    s = scs_cn_potential_retention(75.0)
    ia = scs_cn_initial_abstraction(s)
    assert scs_cn_runoff(ia, 75.0) == 0.0
    assert scs_cn_runoff(ia - 1.0, 75.0) == 0.0


def test_scs_cn_cn_range_validation():
    """CN outside (0, 100] raises ValueError."""
    with pytest.raises(ValueError):
        scs_cn_potential_retention(0.0)
    with pytest.raises(ValueError):
        scs_cn_potential_retention(101.0)
